"""Compare completed independent-layout runs on the same Gold population."""

import argparse
import json
from pathlib import Path

from _input_paths import result_input_path

from _experiment import BENCHMARK, DATASETS, METHODS, load


def read_records(path):
    path = result_input_path(path)
    records = {}
    with path.open(encoding="utf-8-sig") as stream:
        for line in stream:
            if line.strip():
                row = json.loads(line)
                key = row["chunk_id"]
                if key in records:
                    raise ValueError(f"Duplicate chunk_id: {key}")
                records[key] = row
    return records


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", required=True, choices=sorted(p.stem for p in DATASETS.glob("*.json")))
    parser.add_argument("--results-root", type=Path)
    parser.add_argument("--methods", nargs="+", default=["rule_based", "semantic_v3", "pre_hsv", "sgstr"],
                        choices=sorted(p.stem for p in METHODS.glob("*.json") if p.stem != "extracted"))
    args = parser.parse_args()
    dataset = load(DATASETS / (args.dataset + ".json"))
    if dataset["runner"] == "registered":
        parser.error("The registered benchmark uses scripts/sgstr_relative/compare_abc_semantic.py.")
    root = args.results_root or BENCHMARK / dataset["results"]
    result = {}
    shared = None
    for method in args.methods:
        records = read_records(root / method / "gold_evaluation_records.jsonl")
        index = {key: (row["gold_period_keys"], row["original_period_keys"], row["original_value_exact"])
                 for key, row in records.items()}
        if shared is None:
            shared = index
            if not shared:
                raise ValueError("No evaluated records.")
            result["extracted"] = {
                "records": len(records),
                "period_set_accuracy": sum(r["original_chunk_exact"] for r in records.values()) / len(records),
                "ordered_mapping_accuracy": sum(r["original_value_exact"] for r in records.values()) / len(records),
            }
        elif shared != index:
            raise ValueError(f"{method} uses different Gold rows or extracted provenance.")
        issued = [r for r in records.values() if r["decision"] in {"KEEP_VERIFIED", "RECONCILE"}]
        wrong = sum(not row["final_chunk_exact"] for row in issued)
        n = len(records)
        result[method] = {
            "records": n,
            "period_set_accuracy": sum(r["final_chunk_exact"] for r in records.values()) / n,
            "ordered_mapping_accuracy": sum(r["final_value_exact"] for r in records.values()) / n,
            "corrected_mismatches": sum(r["corrected_mismatch"] for r in records.values()),
            "false_corrections": sum(r["false_correction"] for r in records.values()),
            "wrong_publications": wrong,
            "issuance_precision": (len(issued) - wrong) / len(issued) if issued else None,
            "issuance_coverage": len(issued) / n,
        }
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
