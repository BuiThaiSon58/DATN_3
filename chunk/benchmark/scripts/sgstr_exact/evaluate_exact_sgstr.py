#!/usr/bin/env python3
"""Post-hoc Gold evaluation for exact RQ1c SG-STR benchmark inference."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path


ROOT = Path(__file__).resolve().parents[4]
BENCH = ROOT / "chunk" / "benchmark"
RELATIVE_SCRIPTS = Path(__file__).resolve().parents[1] / "sgstr_relative"
sys.path.insert(0, str(RELATIVE_SCRIPTS))

from src.sgstr.failure_taxonomy import FAILURE_GROUPS, classify_failure_reason  # noqa: E402


def read_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8-sig").splitlines() if line.strip()]


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def period_key(period: dict | None) -> tuple:
    period = period or {}
    kind = period.get("type")
    if kind == "POINT_IN_TIME":
        return (kind, period.get("date"))
    if kind == "RANGE":
        return (kind, period.get("start"), period.get("end"))
    if kind == "YEAR":
        return (kind, period.get("year") or period.get("label"))
    return (str(kind),)


def key_from_serialized(value: list | tuple) -> tuple:
    return tuple(value)


def rate(numerator: int, denominator: int) -> float | None:
    return round(numerator / denominator, 6) if denominator else None


def evaluate_population(
    record_ids: list[str], decisions: dict[str, dict], evidence: dict[str, dict],
    initial: dict[str, dict], gold: dict[str, dict],
) -> tuple[dict, list[dict]]:
    rows: list[dict] = []
    abstain_reasons: Counter[str] = Counter()
    failure_groups: Counter[str] = Counter()
    failure_group_mapping_statuses: Counter[str] = Counter()
    unmapped_failure_reasons: Counter[str] = Counter()
    decisions_count: Counter[str] = Counter()
    e1_status: Counter[str] = Counter()
    e2_status: Counter[str] = Counter()
    constraint_details = {
        "c7_child_parent_conflict": Counter(),
        "c8_parent_group_coverage": Counter(),
    }
    constraint_failures = {
        "c7_child_parent_conflict": 0,
        "c8_parent_group_coverage": 0,
    }
    value_total = value_initial_correct = value_final_correct = 0
    values_fixed = values_harmed = 0
    source_values_emitted = source_values_correct = 0

    for record_id in record_ids:
        decision = decisions[record_id]
        evidence_row = evidence[record_id]
        initial_row = initial[record_id]
        gold_row = gold[record_id]
        decisions_count[decision["decision"]] += 1
        e1_status[str((evidence_row.get("e1") or {}).get("status"))] += 1
        e2_status[str((evidence_row.get("e2") or {}).get("status"))] += 1
        for constraint_name in constraint_details:
            constraint = (decision.get("constraints") or {}).get(constraint_name) or {}
            constraint_details[constraint_name][str(constraint.get("details"))] += 1
            if constraint.get("passed") is False:
                constraint_failures[constraint_name] += 1
        if decision["decision"] == "ABSTAIN":
            abstain_reasons[str(decision.get("reason"))] += 1
            failure_reason = decision.get("failure_reason", decision.get("reason"))
            failure_group = decision.get("failure_group")
            mapping_status = decision.get("failure_group_mapping_status")
            if mapping_status is None:
                failure_group, mapping_status = classify_failure_reason(failure_reason)
            failure_group_mapping_statuses[str(mapping_status)] += 1
            if failure_group is not None:
                failure_groups[str(failure_group)] += 1
            elif mapping_status == "UNMAPPED":
                unmapped_failure_reasons[str(failure_reason)] += 1
        else:
            failure_reason = None
            failure_group = None
            mapping_status = "NOT_APPLICABLE"

        gold_map = {
            int(item["value_index"]): period_key(item.get("canonical_period"))
            for item in gold_row.get("gold_value_period_mappings") or []
        }
        initial_map = {
            int(item["value_index"]): period_key(item.get("initial_period"))
            for item in initial_row.get("initial_value_period_mappings") or []
        }
        source_map = {
            int(item["value_index"]): period_key(item.get("period"))
            for item in (evidence_row.get("e2") or {}).get("alignment_evidence") or []
            if item.get("period")
        }
        if decision["decision"] == "RECONCILE":
            final_map = source_map
        else:
            final_map = initial_map

        if set(initial_map) != set(gold_map):
            raise RuntimeError(f"Initial/Gold value-index mismatch for {record_id}")
        if decision["decision"] == "RECONCILE" and set(final_map) != set(gold_map):
            raise RuntimeError(f"Incomplete reconciled value mapping for {record_id}")

        initial_value_flags = {idx: initial_map[idx] == gold_map[idx] for idx in gold_map}
        final_value_flags = {idx: final_map[idx] == gold_map[idx] for idx in gold_map}
        value_total += len(gold_map)
        value_initial_correct += sum(initial_value_flags.values())
        value_final_correct += sum(final_value_flags.values())
        values_fixed += sum(not initial_value_flags[idx] and final_value_flags[idx] for idx in gold_map)
        values_harmed += sum(initial_value_flags[idx] and not final_value_flags[idx] for idx in gold_map)
        source_values_emitted += len(source_map)
        source_values_correct += sum(source_map[idx] == gold_map.get(idx) for idx in source_map)

        gold_set = sorted(set(gold_map.values()))
        initial_set = sorted(set(key_from_serialized(item) for item in decision["original_period_keys"]))
        final_set = sorted(set(key_from_serialized(item) for item in decision["final_period_keys"]))
        original_set_correct = initial_set == gold_set
        final_set_correct = final_set == gold_set
        original_mapping_correct = all(initial_value_flags.values())
        final_mapping_correct = all(final_value_flags.values())
        rows.append({
            "record_id": record_id,
            "chunk_id": decision["chunk_id"],
            "decision": decision["decision"],
            "reason": decision["reason"],
            "failure_reason": failure_reason,
            "failure_group": failure_group,
            "failure_group_mapping_status": mapping_status,
            "e1_status": (evidence_row.get("e1") or {}).get("status"),
            "e2_status": (evidence_row.get("e2") or {}).get("status"),
            "value_count": len(gold_map),
            "original_set_correct": original_set_correct,
            "final_set_correct": final_set_correct,
            "original_mapping_correct": original_mapping_correct,
            "final_mapping_correct": final_mapping_correct,
            "corrected_set_mismatch": (
                not original_set_correct and decision["decision"] == "RECONCILE" and final_set_correct
            ),
            "false_correction_of_correct_set": (
                original_set_correct and decision["decision"] == "RECONCILE" and not final_set_correct
            ),
            "wrong_reconcile_set": decision["decision"] == "RECONCILE" and not final_set_correct,
            "corrected_mapping_mismatch": (
                not original_mapping_correct and decision["decision"] == "RECONCILE" and final_mapping_correct
            ),
            "false_correction_of_correct_mapping": (
                original_mapping_correct and decision["decision"] == "RECONCILE" and not final_mapping_correct
            ),
            "initial_period_keys": json.dumps(initial_set, ensure_ascii=False),
            "final_period_keys": json.dumps(final_set, ensure_ascii=False),
            "gold_period_keys": json.dumps(gold_set, ensure_ascii=False),
        })

    initial_set_correct = sum(row["original_set_correct"] for row in rows)
    final_set_correct = sum(row["final_set_correct"] for row in rows)
    initial_mapping_correct = sum(row["original_mapping_correct"] for row in rows)
    final_mapping_correct = sum(row["final_mapping_correct"] for row in rows)
    mismatches = len(rows) - initial_set_correct
    mapping_mismatches = len(rows) - initial_mapping_correct
    mismatch_abstain_reasons = Counter(
        row["reason"] for row in rows
        if not row["original_set_correct"] and row["decision"] == "ABSTAIN"
    )
    summary = {
        "records": len(rows),
        "values": value_total,
        "decision_counts": {key: decisions_count.get(key, 0) for key in ("KEEP_VERIFIED", "RECONCILE", "ABSTAIN")},
        "e1_status_counts": dict(e1_status),
        "e2_status_counts": dict(e2_status),
        "constraint_details": {
            name: dict(counts) for name, counts in constraint_details.items()
        },
        "constraint_failures": constraint_failures,
        "chunk_set_accuracy_before": rate(initial_set_correct, len(rows)),
        "chunk_set_accuracy_after": rate(final_set_correct, len(rows)),
        "chunk_set_correct_before": initial_set_correct,
        "chunk_set_correct_after": final_set_correct,
        "chunk_set_mismatches_before": mismatches,
        "chunk_set_mismatches_corrected": sum(row["corrected_set_mismatch"] for row in rows),
        "chunk_set_mismatches_reconciled_wrong": sum(row["wrong_reconcile_set"] for row in rows if not row["original_set_correct"]),
        "chunk_set_mismatches_abstained": sum(row["decision"] == "ABSTAIN" and not row["original_set_correct"] for row in rows),
        "chunk_set_mismatches_kept_unresolved": sum(row["decision"] == "KEEP_VERIFIED" and not row["original_set_correct"] for row in rows),
        "correct_chunk_sets_abstained": sum(row["decision"] == "ABSTAIN" and row["original_set_correct"] for row in rows),
        "correct_chunk_sets_reconciled": sum(row["decision"] == "RECONCILE" and row["original_set_correct"] for row in rows),
        "false_corrections_of_correct_sets": sum(row["false_correction_of_correct_set"] for row in rows),
        "value_mapping_accuracy_before": rate(value_initial_correct, value_total),
        "value_mapping_accuracy_after": rate(value_final_correct, value_total),
        "value_mappings_correct_before": value_initial_correct,
        "value_mappings_correct_after": value_final_correct,
        "value_mappings_fixed": values_fixed,
        "value_mappings_harmed": values_harmed,
        "row_mapping_accuracy_before": rate(initial_mapping_correct, len(rows)),
        "row_mapping_accuracy_after": rate(final_mapping_correct, len(rows)),
        "row_mapping_mismatches_before": mapping_mismatches,
        "row_mapping_mismatches_corrected": sum(row["corrected_mapping_mismatch"] for row in rows),
        "false_corrections_of_correct_mappings": sum(row["false_correction_of_correct_mapping"] for row in rows),
        "source_mapping_emitted_values": source_values_emitted,
        "source_mapping_correct_values": source_values_correct,
        "source_mapping_precision": rate(source_values_correct, source_values_emitted),
        "abstain_reasons": dict(abstain_reasons.most_common()),
        "failure_group_counts": {
            name: failure_groups.get(name, 0) for name in FAILURE_GROUPS
        },
        "failure_group_mapping_status_counts": dict(failure_group_mapping_statuses),
        "unmapped_failure_reasons": dict(unmapped_failure_reasons),
        "mismatch_abstain_reasons": dict(mismatch_abstain_reasons.most_common()),
    }
    return summary, rows


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--inference-dir", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()

    manifest_path = args.inference_dir / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    decisions_path = args.inference_dir / "decisions.jsonl"
    evidence_path = args.inference_dir / "source_evidence.jsonl"
    if manifest.get("status") != "INFERENCE_COMPLETE_BEFORE_GOLD_ACCESS":
        raise RuntimeError("Inference/Gold separation marker missing")
    if manifest.get("decisions_sha256") != sha256(decisions_path):
        raise RuntimeError("Decision output hash mismatch")
    if manifest.get("source_evidence_sha256") != sha256(evidence_path):
        raise RuntimeError("Source-evidence output hash mismatch")

    # Gold is opened only after the inference hash gate above.
    decisions = {row["record_id"]: row for row in read_jsonl(decisions_path)}
    evidence = {row["record_id"]: row for row in read_jsonl(evidence_path)}
    initial_path = BENCH / "data/development/extracted/extracted_provenance.jsonl"
    gold_path = BENCH / "data/development/gold/value_period_gold.jsonl"
    registry_path = BENCH / "data/development/source" / "benchmark_records.jsonl"
    initial = {row["record_id"]: row for row in read_jsonl(initial_path)}
    gold_all = {row["record_id"]: row for row in read_jsonl(gold_path)}
    registry = {row["record_id"]: row for row in read_jsonl(registry_path)}
    universe = set(decisions)
    if not (universe == set(evidence) == set(initial) == set(gold_all) == set(registry)):
        raise RuntimeError("Inference, registry, extracted provenance and Gold populations differ")
    approved = sorted(record_id for record_id in universe if gold_all[record_id].get("annotation_status") == "HUMAN_APPROVED")
    excluded = sorted(record_id for record_id in universe if gold_all[record_id].get("annotation_status") == "EXCLUDED")
    if len(approved) + len(excluded) != len(universe):
        raise RuntimeError("Unexpected Gold annotation status")

    populations = {"all_approved": approved}
    for split in ("dev", "test"):
        populations[split] = [record_id for record_id in approved if registry[record_id]["dataset_split"] == split]
    for stratum in sorted({registry[record_id].get("benchmark_stratum") for record_id in approved}):
        populations[str(stratum).lower()] = [
            record_id for record_id in approved
            if registry[record_id].get("benchmark_stratum") == stratum
        ]
    summaries = {}
    all_rows = []
    for name, ids in populations.items():
        summaries[name], rows = evaluate_population(ids, decisions, evidence, initial, gold_all)
        for row in rows:
            row["population"] = name
        if name == "all_approved":
            all_rows = rows

    args.output_dir.mkdir(parents=True, exist_ok=True)
    csv_path = args.output_dir / "candidate_outcomes.csv"
    with csv_path.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(all_rows[0]))
        writer.writeheader()
        writer.writerows(all_rows)
    summary = {
        "classification": "RQ1C_STYLE_POSTHOC_EVALUATION_ON_INDEPENDENT_BENCHMARK",
        "inference_completed_before_gold_access": True,
        "inference_manifest_sha256": sha256(manifest_path),
        "decisions_sha256": sha256(decisions_path),
        "source_evidence_sha256": sha256(evidence_path),
        "gold_sha256": sha256(gold_path),
        "extracted_provenance_sha256": sha256(initial_path),
        "gold_status_counts": {"HUMAN_APPROVED": len(approved), "EXCLUDED": len(excluded)},
        "excluded_record_ids": excluded,
        "populations": summaries,
    }
    summary_path = args.output_dir / "evaluation_summary.json"
    summary_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    overall = summaries["all_approved"]
    report = f"""# SG-STR — đánh giá trên benchmark mới

## Phạm vi

- Inference hoàn tất trước khi mở Gold: **có**.
- Population inference: **479 records**; đánh giá chính trên **{overall['records']} HUMAN_APPROVED records / {overall['values']} value mappings**.
- **11 EXCLUDED records** không đi vào mẫu số accuracy.
- Implementation: gọi trực tiếp E1, E2, C7/C8 và decision policy RQ1c gốc.

## Kết quả chính

| Chỉ số | Trước SG-STR | Sau SG-STR |
|---|---:|---:|
| Chunk period-set accuracy | {overall['chunk_set_accuracy_before']:.4f} ({overall['chunk_set_correct_before']}/{overall['records']}) | {overall['chunk_set_accuracy_after']:.4f} ({overall['chunk_set_correct_after']}/{overall['records']}) |
| Value-period mapping accuracy | {overall['value_mapping_accuracy_before']:.4f} ({overall['value_mappings_correct_before']}/{overall['values']}) | {overall['value_mapping_accuracy_after']:.4f} ({overall['value_mappings_correct_after']}/{overall['values']}) |
| Row mapping accuracy | {overall['row_mapping_accuracy_before']:.4f} | {overall['row_mapping_accuracy_after']:.4f} |

- Decision: `{json.dumps(overall['decision_counts'], ensure_ascii=False)}`.
- Chunk period-set mismatches ban đầu: **{overall['chunk_set_mismatches_before']}**.
- Mismatch được sửa đúng theo period set: **{overall['chunk_set_mismatches_corrected']}**.
- Mismatch còn lại do ABSTAIN: **{overall['chunk_set_mismatches_abstained']}**; KEEP sai chưa giải quyết: **{overall['chunk_set_mismatches_kept_unresolved']}**.
- False corrections trên chunk có period set vốn đúng: **{overall['false_corrections_of_correct_sets']}**.
- Value mappings sửa đúng: **{overall['value_mappings_fixed']}**; value mappings bị làm sai: **{overall['value_mappings_harmed']}**.
- Source mappings đã phát hành trong E2: **{overall['source_mapping_emitted_values']}**, đúng Gold **{overall['source_mapping_correct_values']}**, precision **{overall['source_mapping_precision']}**.

## Trạng thái E1/E2 và abstention

- E1: `{json.dumps(overall['e1_status_counts'], ensure_ascii=False)}`.
- E2: `{json.dumps(overall['e2_status_counts'], ensure_ascii=False)}`.
- C7: `{json.dumps(overall['constraint_details']['c7_child_parent_conflict'], ensure_ascii=False)}`; failures **{overall['constraint_failures']['c7_child_parent_conflict']}**.
- C8: `{json.dumps(overall['constraint_details']['c8_parent_group_coverage'], ensure_ascii=False)}`; failures **{overall['constraint_failures']['c8_parent_group_coverage']}**.
- Lý do ABSTAIN: `{json.dumps(overall['abstain_reasons'], ensure_ascii=False)}`.
- Lý do ABSTAIN riêng trên các mismatch ban đầu: `{json.dumps(overall['mismatch_abstain_reasons'], ensure_ascii=False)}`.

## Cách diễn giải

`Chunk period-set accuracy` tương ứng gần nhất với phép đánh giá RQ1c cũ nhưng không phát hiện hoán đổi kỳ giữa các cột. `Value-period mapping accuracy` là phép kiểm tra mạnh hơn nhờ Gold mới có nhãn cho từng `value_index`. Các kết quả dev và held-out test được lưu riêng trong JSON; không dùng kết quả test để sửa phương pháp.
"""
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
