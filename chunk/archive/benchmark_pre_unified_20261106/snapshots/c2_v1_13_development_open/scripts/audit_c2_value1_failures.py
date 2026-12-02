"""Audit every Stage-2 generation for value_index=1 in a development run."""

from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path


BENCHMARK_DIR = Path(__file__).resolve().parents[2]


def read_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def write_jsonl(path: Path, rows: list[dict]) -> None:
    path.write_text(
        "".join(json.dumps(row, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n" for row in rows),
        encoding="utf-8",
    )


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--run-dir", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()

    inputs = {
        (row["record_id"], row["target_value_index"]): row
        for row in read_jsonl(BENCHMARK_DIR / "inputs" / "qwen_stage2_input.jsonl")
    }
    gold = {
        row["record_id"]: row
        for row in read_jsonl(BENCHMARK_DIR / "sealed" / "value_period_gold.jsonl")
    }
    rows = []
    for generation in read_jsonl(args.run_dir / "raw_stage2_generations.jsonl"):
        if generation["target_value_index"] != 1:
            continue
        record_id = generation["record_id"]
        raw = json.loads(generation["raw_response"]["content"])
        normalized = generation["normalized_sample"]
        record = inputs[(record_id, 1)]
        tokens = {
            word["token_id"]: word["text"]
            for line in record["source_evidence"]["ocr_lines"]
            for word in line["raw_words"]
        }
        gold_mapping = next(
            item
            for item in gold[record_id]["gold_value_period_mappings"]
            if item["value_index"] == 1
        )
        child_ids = list(raw.get("child_header_token_ids") or [])
        gold_ids = list((gold_mapping.get("child_header") or {}).get("evidence_token_ids") or [])
        header_correct = set(child_ids) == set(gold_ids)
        period_correct = raw.get("canonical_period") == gold_mapping["canonical_period"]
        if raw.get("status") == "ABSTAIN":
            diagnosis = "MODEL_ABSTAIN"
        elif not header_correct:
            diagnosis = "WRONG_HEADER_SELECTION"
        elif not period_correct:
            diagnosis = "CORRECT_HEADER_WRONG_PERIOD"
        elif not normalized["valid"]:
            diagnosis = "VALIDATOR_FALSE_REJECT"
        else:
            diagnosis = "VALID_MAPPING"
        rows.append({
            "record_id": record_id,
            "value_index": 1,
            "sample_index": generation["sample_index"],
            "selected_child_token_ids": child_ids,
            "selected_child_text": " ".join(tokens.get(token_id, "<UNKNOWN>") for token_id in child_ids),
            "gold_child_token_ids": gold_ids,
            "gold_child_text": (gold_mapping.get("child_header") or {}).get("raw_text"),
            "model_period": raw.get("canonical_period"),
            "gold_period": gold_mapping["canonical_period"],
            "header_correct": header_correct,
            "period_correct": period_correct,
            "validator_valid": normalized["valid"],
            "validator_failure_category": normalized.get("failure_category"),
            "validator_errors": normalized.get("errors", []),
            "diagnosis": diagnosis,
        })

    args.output_dir.mkdir(parents=True, exist_ok=True)
    write_jsonl(args.output_dir / "value1_generation_audit.jsonl", rows)
    summary = {
        "schema_version": "c2_value1_generation_audit_v1",
        "generation_count": len(rows),
        "record_count": len({row["record_id"] for row in rows}),
        "diagnosis_counts": dict(Counter(row["diagnosis"] for row in rows)),
        "validator_failure_counts": dict(Counter(row["validator_failure_category"] or "NONE" for row in rows)),
        "validator_false_reject_count": sum(row["diagnosis"] == "VALIDATOR_FALSE_REJECT" for row in rows),
    }
    (args.output_dir / "value1_generation_audit_summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
