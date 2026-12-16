"""Score the frozen RQ1 temporal Gold using an existing SG-STR inference run."""

from __future__ import annotations

import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path

import config
from src.sgstr_integration import apply_sgstr, load_inference, sha256, write_json
from src.utils.io import read_jsonl, write_jsonl


def period_key(period):
    if not period:
        return None
    if period.get("type") == "POINT_IN_TIME":
        return ("POINT_IN_TIME", period["date"]) if period.get("date") else None
    if period.get("start") and period.get("end"):
        return ("RANGE", period["start"], period["end"])
    return None


def period_set(context):
    return sorted({key for period in context.get("evidence_periods", []) if (key := period_key(period)) is not None})


def summarize_metric(pairs):
    pairs = list(pairs)
    if not pairs:
        return {"count": 0, "off_accuracy": None, "on_accuracy": None}
    transitions = Counter(pairs)
    before = sum(off for off, _ in pairs)
    after = sum(on for _, on in pairs)
    count = len(pairs)
    return {
        "count": count,
        "off_correct": before,
        "on_correct": after,
        "off_accuracy": before / count,
        "on_accuracy": after / count,
        "delta_percentage_points": 100 * (after - before) / count,
        "relative_gain_percent": 100 * (after - before) / before if before else None,
        "wrong_to_correct": transitions[False, True],
        "correct_to_wrong": transitions[True, False],
        "correct_to_correct": transitions[True, True],
        "wrong_to_wrong": transitions[False, False],
    }


def summarize(rows):
    reconciled = [row for row in rows if row["reconcile_applied"]]
    return {
        "PS_EM": summarize_metric((r["off_ps_exact"], r["on_ps_exact"]) for r in rows),
        "VPM_EM": summarize_metric((r["off_vpm_exact"], r["on_vpm_exact"]) for r in rows),
        "VALUE_PERIOD_ACCURACY": summarize_metric(
            (off == gold, on == gold)
            for r in rows
            for off, on, gold in zip(r["off_value_periods"], r["on_value_periods"], r["gold_value_periods"], strict=True)
        ),
        "reconciled_rows": len(reconciled),
        "reconciled_vpm_correct": sum(r["on_vpm_exact"] for r in reconciled),
        "reconciled_vpm_wrong": sum(not r["on_vpm_exact"] for r in reconciled),
    }


def compare_row(gold, original, updated, audit):
    before, after = original["context"], updated["context"]
    before_values = before["values"]
    after_values = after["values"]
    expected = [v["raw_value"] for v in before_values]
    annotations = gold["gold_value_period_mappings"]
    if (
        expected != gold["values_in_chunk"]
        or expected != [v["raw_value"] for v in after_values]
        or expected != [v["raw_value"] for v in annotations]
        or [v["value_index"] for v in annotations] != list(range(len(expected)))
    ):
        raise ValueError(f"Gold, baseline and SG-STR identities differ for {gold['chunk_id']}")
    keys = [period_key(item["canonical_period"]) for item in annotations]
    if not keys or None in keys:
        raise ValueError(f"Incomplete reference periods for {gold['chunk_id']}")
    target_set = sorted(set(keys))
    if [list(key) for key in target_set] != gold["gold_period_set"]:
        raise ValueError(f"Inconsistent reference period set for {gold['chunk_id']}")
    before_set, after_set = period_set(before), period_set(after)
    before_keys = [period_key(v.get("period")) for v in before_values]
    after_keys = [period_key(v.get("period")) for v in after_values]
    return {
        "chunk_id": gold["chunk_id"], "source_file": gold["source_file"], "physical_page": gold["physical_page"],
        "statement_type": before["statement_type"], "source_period_role": gold["source_period_role"],
        "annotation_status": gold["annotation_status"],
        "comparison_opening_evidence": gold.get("comparison_opening_evidence"),
        "source_row_bbox": gold["source_row_bbox"], "raw_values": expected,
        "decision": audit["decision"], "reason": audit["reason"], "reconcile_applied": audit["applied"],
        "gold_period_set": target_set, "off_period_set": before_set, "on_period_set": after_set,
        "gold_value_periods": keys, "off_value_periods": before_keys, "on_value_periods": after_keys,
        "off_ps_exact": before_set == target_set, "on_ps_exact": after_set == target_set,
        "off_vpm_exact": before_keys == keys, "on_vpm_exact": after_keys == keys,
        "numeric_ocr_log_only": any(item.get("numeric_ocr_log_only", False) for item in annotations),
    }


def compare_multi_period_row(gold, original, updated, audit):
    annotations = gold["source_applicable_periods_by_value"]
    expected = [v["raw_value"] for v in original["context"]["values"]]
    if (
        expected != gold["values_in_chunk"]
        or expected != [v["raw_value"] for v in updated["context"]["values"]]
        or expected != [v["raw_value"] for v in annotations]
        or [v["value_index"] for v in annotations] != list(range(len(expected)))
    ):
        raise ValueError(f"Multi-period cell identity differs for {gold['chunk_id']}")
    value_periods = [[period_key(period) for period in v["periods"]] for v in annotations]
    if any(len(set(keys)) < 2 or None in keys for keys in value_periods):
        raise ValueError(f"Invalid multi-period annotation for {gold['chunk_id']}")
    target = sorted({key for keys in value_periods for key in keys})
    before = period_set(original["context"])
    after = period_set(updated["context"])
    return {
        "chunk_id": gold["chunk_id"], "source_file": gold["source_file"], "physical_page": gold["physical_page"],
        "annotation_status": gold["annotation_status"], "source_period_role": gold["source_period_role"],
        "decision": audit["decision"], "reason": audit["reason"], "reconcile_applied": audit["applied"],
        "gold_period_set": target, "off_period_set": before, "on_period_set": after,
        "gold_value_periods_by_value": value_periods,
        "off_ps_exact": before == target, "on_ps_exact": after == target,
        "off_vpm_exact": None, "on_vpm_exact": None,
    }


def evaluate(gold_dir: Path, inference_dir: Path, output_dir: Path) -> dict:
    gold_path = gold_dir / "value_period_gold.jsonl"
    gold_lock = json.loads((gold_dir / "ANNOTATION_MANIFEST.json").read_text(encoding="utf-8"))
    inference_lock = json.loads((inference_dir / "input_manifest.json").read_text(encoding="utf-8"))
    chunk_digest = sha256(config.CHUNK_FILE)
    if sha256(gold_path) != gold_lock["locked_annotation_sha256"]:
        raise ValueError("The source-verified Gold does not match its manifest")
    if chunk_digest != gold_lock["chunk_population_sha256"] or chunk_digest != inference_lock["chunks_sha256"]:
        raise ValueError("Gold, SG-STR input and canonical RQ1 chunks differ")
    pdf_hashes = {entry["pdf"]: entry["sha256"] for entry in gold_lock["source_pdf_manifest"]}
    if pdf_hashes != inference_lock["pdf_sha256"] or any(
        sha256(config.PDF_DIR / filename) != digest for filename, digest in pdf_hashes.items()
    ):
        raise ValueError("The source PDF files differ between Gold and inference")

    chunks = read_jsonl(config.CHUNK_FILE)
    gold_rows = read_jsonl(gold_path)
    before = {row["chunk_id"]: row for row in chunks if row["chunk_type"] == "table_row"}
    if len(gold_rows) != len(before) or {r["chunk_id"] for r in gold_rows} != before.keys():
        raise ValueError("Gold does not cover the table-chunk population")
    decisions, evidence = load_inference(inference_dir, chunk_digest)
    updated, audit = apply_sgstr(chunks, decisions, evidence)
    after = {r["chunk_id"]: r for r in updated}
    by_id = {r["chunk_id"]: r for r in audit}

    rows, multi_period, pending = [], [], []
    for gold in gold_rows:
        chunk_id = gold["chunk_id"]
        if gold["annotation_status"] == "NEEDS_HUMAN_REVIEW":
            pending.append(chunk_id)
            continue
        if gold["annotation_status"] == "SOURCE_VERIFIED_MULTI_PERIOD":
            multi_period.append(compare_multi_period_row(gold, before[chunk_id], after[chunk_id], by_id[chunk_id]))
            continue
        if gold["annotation_status"] != "SOURCE_VERIFIED":
            raise ValueError(f"Unknown annotation status for {chunk_id}")
        rows.append(compare_row(gold, before[chunk_id], after[chunk_id], by_id[chunk_id]))

    by_pdf = defaultdict(list)
    by_statement = defaultdict(list)
    source_rows = {}
    for row in rows:
        by_pdf[row["source_file"]].append(row)
        by_statement[row["statement_type"]].append(row)
        physical_key = (row["source_file"], row["physical_page"], tuple(row["source_row_bbox"].values()), tuple(row["raw_values"]))
        source_rows.setdefault(physical_key, row)
    if sha256(config.OUTPUT_FILE) != config.FROZEN_POOL_SHA256:
        raise ValueError("The BM25 Top-100 subset does not match its lock")
    in_pool = {candidate["chunk_id"] for q in read_jsonl(config.OUTPUT_FILE) for candidate in q["candidates"]}
    result = {
        "experiment": "RQ1_CORPUS_SGSTR_OFF_VS_ON_SOURCE_VERIFIED_TEMPORAL_ACCURACY",
        "table_chunk_population": len(before),
        "scored_table_chunks": len(rows),
        "scored_percentage_of_table_chunks": 100 * len(rows) / len(before),
        "pending_unscored_table_chunks": len(pending),
        "pending_applied_reconcile": sum(by_id[k]["applied"] for k in pending),
        "verified_multi_period_chunks_scored_for_ps_em_only": len(multi_period),
        "all_decisions": dict(Counter(r["decision"] for r in audit)),
        "gold_sha256": gold_lock["locked_annotation_sha256"],
        "chunks_sha256": chunk_digest,
        "inference_manifest_sha256": sha256(inference_dir / "input_manifest.json"),
        "inference_flags": inference_lock["flags"],
        "overall": summarize(rows),
        "PS_EM_ALL_ANNOTATED_ROWS": summarize_metric(
            (r["off_ps_exact"], r["on_ps_exact"]) for r in [*rows, *multi_period]
        ),
        "PS_EM_MULTI_PERIOD_ROWS_ONLY": summarize_metric(
            (r["off_ps_exact"], r["on_ps_exact"]) for r in multi_period
        ),
        "by_pdf": {file: summarize(records) for file, records in by_pdf.items()},
        "by_statement_type": {kind: summarize(records) for kind, records in by_statement.items()},
        "scored_bm25_top100_table_chunk_subset": summarize([r for r in rows if r["chunk_id"] in in_pool]),
        "deduplicated_source_row_sensitivity": summarize(list(source_rows.values())),
        "without_observed_numeric_ocr_discrepancy": summarize([r for r in rows if not r["numeric_ocr_log_only"]]),
        "without_scope_derived_comparative_opening": summarize(
            [r for r in rows if r["comparison_opening_evidence"] != "EXPLICIT_FISCAL_SCOPE_AND_MATCHED_CURRENT_COLUMN"]
        ),
    }
    output_dir.mkdir(parents=True, exist_ok=False)
    write_json(output_dir / "ACCURACY_SUMMARY.json", result)
    write_jsonl(output_dir / "ROW_RESULTS.jsonl", [*rows, *multi_period])
    print(json.dumps(
        {k: result[k] for k in ("scored_table_chunks", "verified_multi_period_chunks_scored_for_ps_em_only",
                              "pending_unscored_table_chunks", "overall", "PS_EM_ALL_ANNOTATED_ROWS")},
        indent=2,
    ))
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--gold-dir", type=Path, default=config.RQ1_GOLD_DIR / "sgstr_temporal" / "revision_02")
    parser.add_argument("--inference-dir", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()
    evaluate(args.gold_dir, args.inference_dir, args.output_dir)
