#!/usr/bin/env python3
"""Compute a mutually-exclusive recovery funnel for initial temporal mismatches."""

from __future__ import annotations

import argparse
import csv
import json
from collections import Counter, defaultdict
from pathlib import Path


def as_bool(value: str) -> bool:
    return value.strip().lower() == "true"


def rate(numerator: int, denominator: int) -> float:
    return numerator / denominator if denominator else 0.0


def classify(row: dict[str, str]) -> str:
    if as_bool(row["original_set_correct"]):
        raise ValueError("Recovery funnel accepts initial mismatches only")
    if as_bool(row["corrected_set_mismatch"]):
        return "CORRECTED_CORRECTLY"
    if row["decision"] == "ABSTAIN":
        reason = row.get("reason") or "UNSPECIFIED"
        return f"ABSTAIN::{reason}"
    if row["decision"] == "KEEP_VERIFIED":
        return "KEEP_VERIFIED_BUT_GOLD_MISMATCH"
    if row["decision"] == "RECONCILE":
        return "RECONCILED_BUT_STILL_WRONG"
    return f"OTHER::{row.get('decision') or 'UNKNOWN'}"


def summarize(rows: list[dict[str, str]]) -> dict:
    mismatches = [row for row in rows if not as_bool(row["original_set_correct"])]
    outcomes = Counter(classify(row) for row in mismatches)
    corrected = outcomes["CORRECTED_CORRECTLY"]
    wrong_reconcile = outcomes["RECONCILED_BUT_STILL_WRONG"]
    false_verified = outcomes["KEEP_VERIFIED_BUT_GOLD_MISMATCH"]
    abstained = sum(value for key, value in outcomes.items() if key.startswith("ABSTAIN::"))
    denominator = len(mismatches)
    if corrected + wrong_reconcile + false_verified + abstained != denominator:
        raise RuntimeError("Mismatch outcomes are not a complete partition")
    return {
        "initial_mismatches": denominator,
        "corrected_correctly": corrected,
        "correct_mismatch_recovery_rate": rate(corrected, denominator),
        "abstained": abstained,
        "safety_abstention_rate": rate(abstained, denominator),
        "keep_verified_but_gold_mismatch": false_verified,
        "false_verification_rate_on_mismatches": rate(false_verified, denominator),
        "reconciled_but_still_wrong": wrong_reconcile,
        "wrong_reconciliation_rate": rate(wrong_reconcile, denominator),
        "published_reconciliations": corrected + wrong_reconcile,
        "published_correction_precision": rate(corrected, corrected + wrong_reconcile),
        "outcome_attribution": [
            {"outcome": key, "count": value, "share_of_initial_mismatches": rate(value, denominator)}
            for key, value in outcomes.most_common()
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--candidate-outcomes", type=Path, required=True)
    parser.add_argument("--registry", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()

    with args.candidate_outcomes.open("r", encoding="utf-8-sig", newline="") as handle:
        rows = list(csv.DictReader(handle))
    registry = {
        row["record_id"]: row
        for row in (
            json.loads(line)
            for line in args.registry.read_text(encoding="utf-8-sig").splitlines()
            if line.strip()
        )
    }
    if {row["record_id"] for row in rows} != set(registry):
        raise RuntimeError("Candidate outcomes and registry populations differ")

    grouped: dict[str, list[dict[str, str]]] = defaultdict(list)
    grouped["ALL"] = rows
    for row in rows:
        grouped[str(registry[row["record_id"]].get("benchmark_stratum") or "UNSPECIFIED")].append(row)
    summaries = {name: summarize(group) for name, group in sorted(grouped.items())}
    payload = {
        "metric": "MISMATCH_RECOVERY_FUNNEL_V1",
        "definition": (
            "A complete, mutually-exclusive attribution of every initially incorrect "
            "chunk period set to correct recovery, safety abstention reason, false "
            "verification, or wrong reconciliation."
        ),
        "primary_metric": "correct_mismatch_recovery_rate",
        "populations": summaries,
    }
    args.output_dir.mkdir(parents=True, exist_ok=True)
    (args.output_dir / "mismatch_recovery_metric.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )

    overall = summaries["ALL"]
    attribution_rows = "\n".join(
        f"| `{item['outcome']}` | {item['count']} | {item['share_of_initial_mismatches']:.2%} |"
        for item in overall["outcome_attribution"]
    )
    strata_rows = "\n".join(
        f"| {name} | {summary['initial_mismatches']} | {summary['corrected_correctly']} "
        f"| {summary['correct_mismatch_recovery_rate']:.2%} | {summary['abstained']} "
        f"| {summary['keep_verified_but_gold_mismatch']} | {summary['reconciled_but_still_wrong']} |"
        for name, summary in summaries.items() if name != "ALL"
    )
    report = f"""# Mismatch Recovery Funnel

## Định nghĩa

Metric chính là **Correct Mismatch Recovery Rate (CMRR)**:

`CMRR = số mismatch ban đầu được sửa đúng / tổng mismatch ban đầu`.

Để giải thích CMRR, **Mismatch Recovery Funnel (MRF)** phân toàn bộ mismatch
ban đầu thành các outcome loại trừ lẫn nhau. Tổng outcome bắt buộc bằng mẫu số.

## Kết quả tổng thể

- CMRR: **{overall['corrected_correctly']}/{overall['initial_mismatches']} = {overall['correct_mismatch_recovery_rate']:.2%}**.
- Safety abstention: **{overall['abstained']}/{overall['initial_mismatches']} = {overall['safety_abstention_rate']:.2%}**.
- Giữ `KEEP_VERIFIED` nhưng vẫn sai Gold: **{overall['keep_verified_but_gold_mismatch']}/{overall['initial_mismatches']} = {overall['false_verification_rate_on_mismatches']:.2%}**.
- Reconcile sai: **{overall['reconciled_but_still_wrong']}**.
- Precision của các correction đã phát hành: **{overall['published_correction_precision']:.2%}**.

| Outcome cuối | Số mismatch | Tỷ trọng |
|---|---:|---:|
{attribution_rows}

## Theo stratum

| Stratum | Mismatch | Sửa đúng | CMRR | Abstain | Keep nhưng sai | Reconcile sai |
|---|---:|---:|---:|---:|---:|---:|
{strata_rows}

## Diễn giải

CMRR thấp chủ yếu không phải do SG-STR phát hành correction sai. Nút thắt là
phương pháp từ chối khi nguồn chưa xác minh duy nhất được ngày đầu năm, kỳ
trước hoặc ngày bắt đầu interval. Nhóm `KEEP_VERIFIED_BUT_GOLD_MISMATCH` phản
ánh lỗi khác: E2 đồng ý với Extracted provenance nhưng cả hai vẫn không khớp
Gold; đây là false verification/unresolved mismatch, không phải false correction.
"""
    (args.output_dir / "MISMATCH_RECOVERY_METRIC.md").write_text(report, encoding="utf-8")
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
