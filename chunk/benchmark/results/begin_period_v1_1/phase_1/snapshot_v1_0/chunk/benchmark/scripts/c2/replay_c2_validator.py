"""Replay saved raw Stage-2 responses through the current validator without LLM calls."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

from c2_core import aggregate_record_output, normalize_stage2_response, vote_stage2_samples


BENCHMARK_DIR = Path(__file__).resolve().parents[2]


def read_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def canonical_json(value: dict) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--run-dir", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)

    stage1_inputs = {row["record_id"]: row for row in read_jsonl(BENCHMARK_DIR / "inputs" / "qwen_stage1_input.jsonl")}
    stage2_inputs = {
        (row["record_id"], row["target_value_index"]): row
        for row in read_jsonl(BENCHMARK_DIR / "inputs" / "qwen_stage2_input.jsonl")
    }
    stage1_results = {
        row["record_id"]: row["normalized_result"]
        for row in read_jsonl(args.run_dir / "stage1_results.jsonl")
    }
    originals = {row["record_id"]: row for row in read_jsonl(args.run_dir / "normalized_output.jsonl")}
    raw_by_value: dict[tuple[str, int], list[dict]] = {}
    for row in read_jsonl(args.run_dir / "raw_stage2_generations.jsonl"):
        raw_by_value.setdefault((row["record_id"], row["target_value_index"]), []).append(row)

    outputs = []
    for record_id, original in originals.items():
        value_runs = []
        for value in stage1_inputs[record_id]["candidate_anchor"]["ordered_values"]:
            value_index = value["value_index"]
            input_record = stage2_inputs[(record_id, value_index)]
            raw_rows = sorted(raw_by_value[(record_id, value_index)], key=lambda row: row["sample_index"])
            samples = [
                normalize_stage2_response(row["raw_response"]["content"], input_record, row["sample_index"])
                for row in raw_rows
            ]
            value_runs.append({
                "target_value_index": value_index,
                "input_record": input_record,
                "samples": samples,
                "vote": vote_stage2_samples(samples),
            })
        outputs.append(
            aggregate_record_output(
                stage1_inputs[record_id],
                stage1_results[record_id],
                value_runs,
                original["generation"],
                original["sampling"],
            )
        )

    output_path = args.output_dir / "normalized_output.jsonl"
    output_path.write_text("".join(canonical_json(row) + "\n" for row in outputs), encoding="utf-8")
    manifest = {
        "schema_version": "c2_validator_replay_manifest_v1",
        "mode": "VALIDATOR_REPLAY_NO_MODEL_CALLS",
        "source_run": str(args.run_dir.as_posix()),
        "source_raw_sha256": sha256(args.run_dir / "raw_stage2_generations.jsonl"),
        "record_count": len(outputs),
        "output_path": str(output_path.as_posix()),
        "output_sha256": sha256(output_path),
        "decision_counts": {
            status: sum(row["source_reconstruction"]["status"] == status for row in outputs)
            for status in ("COMPLETE", "ABSTAIN", "FAILED")
        },
        "held_out_access": False,
        "canonical_prediction_written": False,
    }
    (args.output_dir / "replay_manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps(manifest, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
