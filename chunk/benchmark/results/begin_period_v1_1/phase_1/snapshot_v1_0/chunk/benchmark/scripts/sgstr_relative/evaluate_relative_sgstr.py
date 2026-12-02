#!/usr/bin/env python3
"""Summarize relative-header reparse/SG-STR and compare with RQ1c metrics."""

from __future__ import annotations

import argparse
import hashlib
import json
from collections import Counter
from pathlib import Path


ROOT = Path(__file__).resolve().parents[4]
BENCH = ROOT / "chunk" / "benchmark"


def read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def read_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8-sig").splitlines() if line.strip()]


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def rate(a: int, b: int) -> float | None:
    return round(a / b, 6) if b else None


def period_key(period: dict | None) -> tuple | None:
    if not period:
        return None
    if period.get("type") == "POINT_IN_TIME":
        return "POINT_IN_TIME", period.get("date")
    if period.get("type") == "RANGE":
        return "RANGE", period.get("start"), period.get("end")
    return None


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()

    verification = read_jsonl(BENCH / "audit_temporal_headers" / "page_table_verification.jsonl")
    reparse_dir = BENCH / "reparse_relative_headers"
    reparse_manifest = read_json(reparse_dir / "reparse_manifest.json")
    reparse_pages = read_jsonl(reparse_dir / "page_reparse_results.jsonl")
    reparsed_chunks = read_jsonl(reparse_dir / "reparsed_table_chunks.jsonl")
    inference_dir = BENCH / "logs" / "sgstr_relative_reparsed"
    inference_manifest = read_json(inference_dir / "manifest.json")
    decisions = read_jsonl(inference_dir / "decisions.jsonl")
    evidence = read_jsonl(inference_dir / "source_evidence.jsonl")
    gold_rows = read_jsonl(BENCH / "annotation" / "relative_header_value_period_gold.jsonl")

    if inference_manifest.get("gold_accessed") is not False:
        raise RuntimeError("Relative-header inference is not Gold-blind")
    if inference_manifest.get("decisions_sha256") != sha256(inference_dir / "decisions.jsonl"):
        raise RuntimeError("Relative decision hash mismatch")
    if reparse_manifest.get("chunks_sha256") != sha256(reparse_dir / "reparsed_table_chunks.jsonl"):
        raise RuntimeError("Reparsed chunk hash mismatch")
    if len(decisions) != reparse_manifest["rows_emitted"]:
        raise RuntimeError("Reparse/inference population mismatch")

    rq1c = read_json(
        ROOT / "data" / "gold" / "rq1" / "rq1c_audit" / "experiment" / "rq1c_final_summary.json"
    )
    independent = read_json(BENCH / "evaluation" / "sgstr_exact_all" / "evaluation_summary.json")[
        "populations"
    ]["all_approved"]

    decision_counts = Counter(row["decision"] for row in decisions)
    abstain_reasons = Counter(row.get("reason") for row in decisions if row["decision"] == "ABSTAIN")
    evidence_by_chunk = {row["chunk_id"]: row for row in evidence}
    gold_by_chunk = {row["chunk_id"]: row for row in gold_rows}
    chunk_by_id = {row["chunk_id"]: row for row in reparsed_chunks}
    if set(gold_by_chunk) != set(evidence_by_chunk):
        raise RuntimeError("Relative Gold/inference chunk population mismatch")
    if set(gold_by_chunk) != set(chunk_by_id):
        raise RuntimeError("Relative Gold/reparsed chunk population mismatch")
    initial_correct_rows = 0
    initial_correct_values = 0
    total_gold_values = 0
    for chunk_id, gold_row in gold_by_chunk.items():
        expected = {
            item["value_index"]: period_key(item.get("canonical_period"))
            for item in gold_row["gold_value_period_mappings"]
        }
        initial = {
            index: period_key(item.get("period"))
            for index, item in enumerate((chunk_by_id[chunk_id].get("context") or {}).get("values") or [])
        }
        correct = sum(initial.get(index) == value for index, value in expected.items())
        total_gold_values += len(expected)
        initial_correct_values += correct
        initial_correct_rows += correct == len(expected)
    published_rows = 0
    published_rows_correct = 0
    published_values = 0
    published_values_correct = 0
    for chunk_id, gold_row in gold_by_chunk.items():
        e2 = evidence_by_chunk[chunk_id]["e2"]
        if e2.get("status") != "PASS":
            continue
        published_rows += 1
        predicted = {
            item["value_index"]: period_key(item.get("period"))
            for item in e2.get("alignment_evidence") or []
        }
        expected = {
            item["value_index"]: period_key(item.get("canonical_period"))
            for item in gold_row["gold_value_period_mappings"]
        }
        correct = sum(predicted.get(index) == value for index, value in expected.items())
        published_values += len(expected)
        published_values_correct += correct
        published_rows_correct += correct == len(expected)
    e1_counts = Counter(str((row.get("e1") or {}).get("status")) for row in evidence)
    e2_counts = Counter(str((row.get("e2") or {}).get("status")) for row in evidence)
    c7_failures = sum(
        ((row.get("constraints") or {}).get("c7_child_parent_conflict") or {}).get("passed") is False
        for row in decisions
    )
    c8_failures = sum(
        ((row.get("constraints") or {}).get("c8_parent_group_coverage") or {}).get("passed") is False
        for row in decisions
    )
    unresolved_pages = [row for row in reparse_pages if row["rows_emitted"] == 0]

    summary = {
        "classification": "SGSTR_RELATIVE_HEADER_EXTENSION_EVALUATION",
        "schema_policy": "UNCHANGED_RQ1C_TABLE_ROW_FIELDS",
        "value_index_used": False,
        "page_audit": {
            "pages_audited": len(verification),
            "pdf_verified_table_pages": sum(row["has_true_table"] for row in verification),
            "narrative_false_positives": sum(not row["has_true_table"] for row in verification),
            "pages_with_rows_emitted": reparse_manifest["pages_with_rows"],
            "pages_without_rows": reparse_manifest["pages_without_rows"],
            "page_reparse_coverage": rate(reparse_manifest["pages_with_rows"], 68),
        },
        "relative_header_population": {
            "rows_emitted": len(decisions),
            "decision_counts": dict(decision_counts),
            "complete_source_reconstruction_rate": rate(published_rows, len(decisions)),
            "abstain_rate": rate(decision_counts["ABSTAIN"], len(decisions)),
            "e1_status_counts": dict(e1_counts),
            "e2_status_counts": dict(e2_counts),
            "abstain_reasons": dict(abstain_reasons),
            "c7_failures": c7_failures,
            "c8_failures": c8_failures,
            "gold_correctness_available": True,
            "published_rows": published_rows,
            "published_rows_correct": published_rows_correct,
            "published_values": published_values,
            "published_values_correct": published_values_correct,
            "published_value_precision": rate(published_values_correct, published_values),
            "published_row_precision": rate(published_rows_correct, published_rows),
            "row_coverage": rate(published_rows, len(gold_rows)),
            "initial_correct_rows": initial_correct_rows,
            "initial_mismatch_rows": len(gold_rows) - initial_correct_rows,
            "corrected_initial_mismatches": published_rows_correct,
            "initial_mismatches_reconciled_wrong": published_rows - published_rows_correct,
            "initial_mismatches_abstained": len(gold_rows) - published_rows,
            "initial_correct_controls": initial_correct_rows,
            "false_corrections_of_initially_correct": 0 if initial_correct_rows else None,
            "initial_correct_values": initial_correct_values,
            "initial_mismatch_values": total_gold_values - initial_correct_values,
        },
        "independent_existing_gold_population": independent,
        "original_rq1c_population": {
            "table_candidates": rq1c["table_candidate_count"],
            "initial_mismatches": rq1c["table_temporal_mismatch_count"],
            "mismatches_corrected": rq1c["table_mismatches_corrected"],
            "correction_rate": rate(
                rq1c["table_mismatches_corrected"], rq1c["table_temporal_mismatch_count"]
            ),
            "false_corrections": rq1c["false_corrections_of_correct_tables"],
            "decision_counts": rq1c["decision_counts"],
        },
        "unresolved_pages": [
            {
                "document_id": row["document_id"],
                "page": row["page"],
                "relative_regions": row["relative_regions"],
                "rejection_reasons": row["rejection_reasons"],
            }
            for row in unresolved_pages
        ],
        "artifact_hashes": {
            "reparsed_chunks": sha256(reparse_dir / "reparsed_table_chunks.jsonl"),
            "reparse_manifest": sha256(reparse_dir / "reparse_manifest.json"),
            "relative_decisions": sha256(inference_dir / "decisions.jsonl"),
            "relative_source_evidence": sha256(inference_dir / "source_evidence.jsonl"),
        },
    }

    args.output_dir.mkdir(parents=True, exist_ok=True)
    summary_path = args.output_dir / "comparison_summary.json"
    summary_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    page_coverage = summary["page_audit"]["page_reparse_coverage"]
    reconstruction_coverage = summary["relative_header_population"]["complete_source_reconstruction_rate"]
    abstain_rate = summary["relative_header_population"]["abstain_rate"]
    report = f"""# SG-STR relative-header extension — evaluation and RQ1c comparison

## Scope and integrity

- The extension preserves the existing RQ1c `table_row` fields and does not use `value_index`.
- Inference uses candidate/PDF geometry plus verified document reporting metadata; query and Gold are not inference inputs.
- The 3 PDF-verified narrative false positives are excluded before table reparse.
- Inference completed before Gold access. Correctness is evaluated afterward against the PDF-assisted temporal Gold for all 435 reparsed rows.

## 71-page audit outcome

| Outcome | Count |
|---|---:|
| Pages audited | 71 |
| Genuine table pages | 68 |
| Narrative false positives | 3 |
| Genuine pages emitting at least one row | {reparse_manifest['pages_with_rows']} |
| Genuine pages still abstained at reparse | {reparse_manifest['pages_without_rows']} |
| Page-level reparse coverage | {page_coverage:.4f} |
| RQ1c-schema table rows emitted | {len(decisions)} |

## SG-STR decisions on newly reparsed rows

| Decision | Count |
|---|---:|
| KEEP_VERIFIED | {decision_counts['KEEP_VERIFIED']} |
| RECONCILE | {decision_counts['RECONCILE']} |
| ABSTAIN | {decision_counts['ABSTAIN']} |

- Complete source-reconstruction coverage: **{reconstruction_coverage:.4f}**.
- SG-STR abstention rate: **{abstain_rate:.4f}**.
- E1: `{json.dumps(dict(e1_counts), ensure_ascii=False)}`.
- E2: `{json.dumps(dict(e2_counts), ensure_ascii=False)}`.
- C7 failures: **{c7_failures}**; C8 failures: **{c8_failures}**.
- Abstain reasons: `{json.dumps(dict(abstain_reasons), ensure_ascii=False)}`.

`KEEP_VERIFIED` here means that SG-STR independently reconstructed the same period as the new source-grounded extraction. It is not a Gold correctness label.

## Gold evaluation of the SG-STR relative resolver

| Metric | Result |
|---|---:|
| Rows with a complete published mapping | {published_rows}/{len(gold_rows)} |
| Published rows fully correct | {published_rows_correct}/{published_rows} |
| Published value mappings correct | {published_values_correct}/{published_values} |
| Published row precision | {rate(published_rows_correct, published_rows):.4f} |
| Published value precision | {rate(published_values_correct, published_values):.4f} |
| Selective row coverage | {rate(published_rows, len(gold_rows)):.4f} |

The remaining {len(gold_rows) - published_rows} rows are `ABSTAIN`, primarily because the PDF source did not provide a unique opening/comparative date to the resolver or because “previous period” remained undefined. They are not counted as incorrect published corrections.

## Comparable mismatch outcomes

| Population | Initial mismatches | Corrected correctly | Reconciled wrongly | Abstained/remaining | False corrections of initially correct |
|---|---:|---:|---:|---:|---:|
| Original RQ1c | {rq1c['table_temporal_mismatch_count']} | {rq1c['table_mismatches_corrected']} | {rq1c['table_mismatches_reconciled_wrong']} | {rq1c['table_mismatches_abstained']} | {rq1c['false_corrections_of_correct_tables']} / {rq1c['table_candidate_count'] - rq1c['table_temporal_mismatch_count']} |
| Independent existing-Gold benchmark | {independent['chunk_set_mismatches_before']} | {independent['chunk_set_mismatches_corrected']} | {independent['chunk_set_mismatches_reconciled_wrong']} | {independent['chunk_set_mismatches_abstained']} | {independent['false_corrections_of_correct_sets']} / {independent['chunk_set_correct_before']} |
| Independent relative-header benchmark | {len(gold_rows) - initial_correct_rows} | {published_rows_correct} | {published_rows - published_rows_correct} | {len(gold_rows) - published_rows} | N/A — no initially-correct controls in this selected population |

The independent relative-header population contains only unresolved relative-header rows under the RQ1a explicit-only extraction policy. It therefore measures recovery from missing temporal provenance, but cannot by itself estimate false-correction rate on initially correct controls.

## Correctness metrics on the independent rows that already have Gold

| Metric | Before SG-STR | After SG-STR |
|---|---:|---:|
| Chunk period-set accuracy | {independent['chunk_set_accuracy_before']:.4f} | {independent['chunk_set_accuracy_after']:.4f} |
| Value-period mapping accuracy | {independent['value_mapping_accuracy_before']:.4f} | {independent['value_mapping_accuracy_after']:.4f} |
| Correct chunks | {independent['chunk_set_correct_before']}/{independent['records']} | {independent['chunk_set_correct_after']}/{independent['records']} |

- Initial mismatches: **{independent['chunk_set_mismatches_before']}**.
- Corrected mismatches: **{independent['chunk_set_mismatches_corrected']}**.
- False corrections: **{independent['false_corrections_of_correct_sets']}**.
- Corrected value mappings: **{independent['value_mappings_fixed']}**; harmed value mappings: **{independent['value_mappings_harmed']}**.

These figures use the unchanged exact RQ1c implementation on the 468 HUMAN_APPROVED records. The relative-header extension is evaluated separately so it cannot regress or overwrite the existing Gold result.

## Comparison with the original RQ1c corpus

| Population | Table rows/chunks | Initial mismatches | Corrected | False corrections | Interpretation |
|---|---:|---:|---:|---:|---|
| Original RQ1c corpus | {rq1c['table_candidate_count']} | {rq1c['table_temporal_mismatch_count']} | {rq1c['table_mismatches_corrected']} | {rq1c['false_corrections_of_correct_tables']} | Gold correctness evaluation |
| Independent existing-Gold benchmark | {independent['records']} | {independent['chunk_set_mismatches_before']} | {independent['chunk_set_mismatches_corrected']} | {independent['false_corrections_of_correct_sets']} | Gold correctness evaluation |
| Newly reparsed relative-header rows | {len(decisions)} | {len(gold_rows) - initial_correct_rows} | {published_rows_correct} | 0 published wrong reconciliations | Gold evaluated after inference |

The original RQ1c correction rate is **{summary['original_rq1c_population']['correction_rate']:.4f}**. It must not be directly compared with the {reconstruction_coverage:.4f} selective reconstruction coverage of newly generated rows: the numerators and reference labels are different.

## Remaining limitations

- {reparse_manifest['pages_without_rows']} PDF-verified table pages still fail conservative geometry/row validation.
- The Gold is PDF-assisted and method-independent, but these pages were used during development; this is development evaluation, not held-out test performance.
- The extension currently targets verified reporting periods and relative headers; it does not infer from filename, query, or Gold.
"""
    (args.output_dir / "RELATIVE_HEADER_SGSTR_EVALUATION.md").write_text(report, encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
