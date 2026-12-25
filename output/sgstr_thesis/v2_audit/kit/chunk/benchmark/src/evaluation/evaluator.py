#!/usr/bin/env python3
"""Evaluate a completed SG-STR run against its Gold.

Inference and evaluation remain separate: this script reads an already completed
SG-STR run and never calls or modifies the SG-STR method.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from collections import Counter
from pathlib import Path

import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
from _input_paths import result_input_path


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
DEFAULT_ROOT = ROOT / "chunk" / "benchmark" / "data/adaptation/gold"


def read_jsonl(path: Path) -> list[dict]:
    path = result_input_path(path)
    return [json.loads(line) for line in path.read_text(encoding="utf-8-sig").splitlines() if line]


def write_jsonl(path: Path, rows: list[dict]) -> None:
    path.write_text(
        "".join(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n" for row in rows),
        encoding="utf-8",
    )


def sha256(path: Path) -> str:
    path = result_input_path(path)
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def period_key(period: dict | None) -> tuple[str, ...] | None:
    if not period:
        return None
    kind = str(period.get("type") or "")
    if kind == "POINT_IN_TIME":
        date = period.get("date")
        return ("POINT_IN_TIME", str(date)) if date else None
    start, end = period.get("start"), period.get("end")
    if start and end:
        # The independent Gold uses a typed POINT/RANGE ontology. YEAR,
        # QUARTER and other extracted interval labels are normalized to RANGE.
        return ("RANGE", str(start), str(end))
    return None


def normalize_emitted_key(value: list | tuple) -> tuple[str, ...]:
    item = tuple(str(part) for part in value)
    if len(item) == 2 and item[0] == "POINT_IN_TIME":
        return item
    if len(item) == 3:
        return ("RANGE", item[1], item[2])
    return item


def exact_set(keys: list[tuple[str, ...]]) -> list[list[str]]:
    return [list(item) for item in sorted(set(keys))]


def rate(numerator: int, denominator: int) -> float | None:
    return round(numerator / denominator, 6) if denominator else None


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--benchmark-root", type=Path, default=DEFAULT_ROOT)
    parser.add_argument("--chunking-root", type=Path, help="Directory containing chunks_clean.jsonl.")
    parser.add_argument(
        "--independent-pdf-root", type=Path,
        help="Source PDF directory when scoring the independent final set.",
    )
    parser.add_argument("--run-dir", type=Path, default=ROOT / "chunk/benchmark/results/adaptation/sgstr")
    parser.add_argument(
        "--include-pdf-manifest",
        type=Path,
        help="Optional JSONL manifest containing source_file values to evaluate.",
    )
    args = parser.parse_args()
    benchmark = args.benchmark_root.resolve()
    pdf_root = (args.independent_pdf_root or (DEFAULT_ROOT.parent / "pdf" if benchmark == DEFAULT_ROOT else benchmark)).resolve()
    run_dir = args.run_dir.resolve()

    gold_path = (benchmark / "value_period_gold.jsonl").resolve()
    chunks_path = ((args.chunking_root or (DEFAULT_ROOT.parent / "chunks" if benchmark == DEFAULT_ROOT else benchmark / "chunking")) / "chunks_clean.jsonl").resolve()
    decisions_path = run_dir / "decisions.jsonl"
    evidence_path = run_dir / "source_evidence.jsonl"
    manifest_path = run_dir / "manifest.json"

    included_source_files = None
    if args.include_pdf_manifest:
        included_source_files = {
            str(row["source_file"])
            for row in read_jsonl(args.include_pdf_manifest.resolve())
            if row.get("source_file")
        }
        if not included_source_files:
            raise RuntimeError("PDF subset manifest contains no source_file values")
    gold_all = [
        row for row in read_jsonl(gold_path)
        if included_source_files is None
        or str(row.get("source_file")) in included_source_files
    ]
    chunks = {
        row["chunk_id"]: row
        for row in read_jsonl(chunks_path)
        if row.get("chunk_type") == "table_row"
        and (
            included_source_files is None
            or str(row.get("source_file")) in included_source_files
        )
    }
    decisions = {row["chunk_id"]: row for row in read_jsonl(decisions_path)}
    evidence = {row["chunk_id"]: row for row in read_jsonl(evidence_path)}
    inference_manifest = json.loads(manifest_path.read_text(encoding="utf-8"))

    approved = {row["chunk_id"]: row for row in gold_all if row.get("annotation_status") == "HUMAN_APPROVED"}
    excluded = [row for row in gold_all if row.get("annotation_status") == "EXCLUDED"]
    expected_ids = set(approved)
    if set(decisions) != set(chunks) or set(evidence) != set(chunks):
        raise RuntimeError("Inference output does not match the complete table-row population")
    if not expected_ids.issubset(decisions):
        raise RuntimeError("Approved Gold is not a subset of SG-STR inference output")

    records: list[dict] = []
    for chunk_id in sorted(expected_ids):
        gold = approved[chunk_id]
        chunk = chunks[chunk_id]
        decision = decisions[chunk_id]
        source = evidence[chunk_id]

        gold_value_keys = [period_key(item.get("canonical_period")) for item in gold["gold_value_period_mappings"]]
        if any(item is None for item in gold_value_keys):
            raise RuntimeError(f"Incomplete approved Gold mapping: {chunk_id}")
        gold_value_keys = [item for item in gold_value_keys if item is not None]

        values = (chunk.get("context") or {}).get("values") or []
        original_value_keys = [period_key(item.get("period")) for item in values]
        original_value_complete = len(original_value_keys) == len(gold_value_keys) and all(
            item is not None for item in original_value_keys
        )

        predicted_by_index: dict[int, tuple[str, ...]] = {}
        for item in (source.get("e2") or {}).get("alignment_evidence") or []:
            key = period_key(item.get("period"))
            index = item.get("value_index")
            if isinstance(index, int) and key is not None:
                predicted_by_index[index] = key
        predicted_value_keys = [predicted_by_index.get(index) for index in range(len(gold_value_keys))]
        predicted_value_complete = len(predicted_by_index) == len(gold_value_keys) and all(
            item is not None for item in predicted_value_keys
        )

        if decision.get("decision") == "RECONCILE" and predicted_value_complete:
            final_value_keys = predicted_value_keys
        else:
            final_value_keys = original_value_keys

        original_set = sorted({normalize_emitted_key(item) for item in decision.get("original_period_keys") or []})
        final_set = sorted({normalize_emitted_key(item) for item in decision.get("final_period_keys") or []})
        gold_set = sorted(set(gold_value_keys))
        original_exact = original_set == gold_set
        final_exact = final_set == gold_set
        original_value_exact = original_value_complete and original_value_keys == gold_value_keys
        final_value_exact = len(final_value_keys) == len(gold_value_keys) and all(
            item is not None for item in final_value_keys
        ) and final_value_keys == gold_value_keys

        records.append({
            "chunk_id": chunk_id,
            "source_file": gold.get("source_file"),
            "source_page": gold.get("source_page"),
            "decision": decision.get("decision"),
            "reason": decision.get("reason"),
            "gold_period_keys": exact_set(gold_value_keys),
            "original_period_keys": [list(item) for item in original_set],
            "final_period_keys": [list(item) for item in final_set],
            "original_chunk_exact": original_exact,
            "final_chunk_exact": final_exact,
            "original_value_exact": original_value_exact,
            "final_value_exact": final_value_exact,
            "corrected_mismatch": (not original_exact) and final_exact,
            "false_correction": original_exact and (not final_exact),
        })

    n = len(records)
    original_correct = sum(row["original_chunk_exact"] for row in records)
    final_correct = sum(row["final_chunk_exact"] for row in records)
    original_value_correct = sum(row["original_value_exact"] for row in records)
    final_value_correct = sum(row["final_value_exact"] for row in records)
    corrected = sum(row["corrected_mismatch"] for row in records)
    false_corrections = sum(row["false_correction"] for row in records)
    initial_mismatches = n - original_correct
    final_mismatches = n - final_correct

    is_adaptation_dev = bool(
        args.include_pdf_manifest
        and "adaptation"
        in {part.lower() for part in args.include_pdf_manifest.resolve().parts}
        and "dev"
        in {part.lower() for part in args.include_pdf_manifest.resolve().parts}
    )
    if args.independent_pdf_root:
        missing_pdfs = {str(row["source_file"]) for row in gold_all} - {
            pdf.name for pdf in pdf_root.glob("*.pdf")
        }
        if missing_pdfs:
            raise ValueError(f"Independent PDF root is missing source files: {sorted(missing_pdfs)}")
    summary = {
        "schema_version": "deferred_35pdf_sgstr_gold_evaluation_v1",
        "status": "EVALUATION_COMPLETE_AFTER_GOLD_OPEN",
        "benchmark_role": (
            "FINAL_INDEPENDENT_GOLD" if args.independent_pdf_root
            else "ADAPTATION_DEVELOPMENT" if is_adaptation_dev else "FINAL_EVALUATION_GOLD"
        ),
        "development_exclusion_note": (
            "Independent final evaluation on PDF-disjoint inputs."
            if args.independent_pdf_root else
            "This subset is authorized for SG-STR error analysis and rule development."
            if is_adaptation_dev else
            "DEV_ACTIVE and TEST_HELD_OUT_ACTIVE were used during SG-STR development and are not the final independent evaluation Gold."
        ),
        "population": {
            "pdf_files": (
                len(included_source_files)
                if included_source_files is not None
                else len(list(pdf_root.glob("*.pdf")))
            ),
            "pdf_files_with_table_rows": len({row.get("source_file") for row in chunks.values()}),
            "all_table_rows": len(chunks),
            "gold_approved_rows": n,
            "gold_excluded_rows": len(excluded),
        },
        "subset": {
            "include_pdf_manifest": (
                str(args.include_pdf_manifest.resolve()) if args.include_pdf_manifest else None
            ),
            "included_source_files": sorted(included_source_files or []),
        },
        "decision_counts_on_approved_gold": dict(Counter(row["decision"] for row in records)),
        "chunk_level": {
            "original_correct": original_correct,
            "original_accuracy": rate(original_correct, n),
            "initial_mismatches": initial_mismatches,
            "corrected_mismatches": corrected,
            "mismatch_recovery_rate": rate(corrected, initial_mismatches),
            "false_corrections": false_corrections,
            "final_correct": final_correct,
            "final_accuracy": rate(final_correct, n),
            "final_mismatches": final_mismatches,
            "net_correct_gain": final_correct - original_correct,
        },
        "value_mapping_level": {
            "rows_original_value_exact": original_value_correct,
            "rows_original_value_exact_rate": rate(original_value_correct, n),
            "rows_final_value_exact": final_value_correct,
            "rows_final_value_exact_rate": rate(final_value_correct, n),
        },
        "integrity": {
            "inference_status": inference_manifest.get("status"),
            "inference_gold_accessed": inference_manifest.get("gold_accessed"),
            "inference_query_accessed": inference_manifest.get("query_accessed"),
            "gold_sha256": sha256(gold_path),
            "chunks_sha256": sha256(chunks_path),
            "decisions_sha256": sha256(decisions_path),
            "source_evidence_sha256": sha256(evidence_path),
        },
    }

    records_path = run_dir / "gold_evaluation_records.jsonl"
    summary_path = run_dir / "gold_evaluation_summary.json"
    write_jsonl(records_path, records)
    summary["integrity"]["evaluation_records_sha256"] = sha256(records_path)
    summary_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
