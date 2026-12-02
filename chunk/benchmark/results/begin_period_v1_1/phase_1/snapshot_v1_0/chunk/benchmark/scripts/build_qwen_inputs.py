#!/usr/bin/env python3
"""Create leakage-controlled Qwen3-4B Stage 1 and Stage 2 input files."""

from __future__ import annotations

import argparse
import copy
import hashlib
import json
from pathlib import Path
from typing import Any, Iterable


def project_root() -> Path:
    return Path(__file__).resolve().parents[3]


def benchmark_root() -> Path:
    return Path(__file__).resolve().parents[1]


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    with path.open("r", encoding="utf-8-sig") as handle:
        for line_number, line in enumerate(handle, 1):
            if not line.strip():
                continue
            try:
                records.append(json.loads(line))
            except json.JSONDecodeError as exc:
                raise ValueError(f"{path}:{line_number}: invalid JSON: {exc}") from exc
    return records


def write_jsonl(path: Path, records: Iterable[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\n") as handle:
        for record in records:
            handle.write(json.dumps(record, ensure_ascii=False, separators=(",", ":")))
            handle.write("\n")


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--input",
        type=Path,
        default=benchmark_root() / "inputs" / "temporal_recovery_input.jsonl",
    )
    args = parser.parse_args()
    bench = benchmark_root()
    root = project_root()
    common_records = read_jsonl(args.input)

    stage1_records: list[dict[str, Any]] = []
    stage2_records: list[dict[str, Any]] = []
    for common in common_records:
        shared = {
            "record_id": common["record_id"],
            "benchmark_status": common["benchmark_status"],
            "candidate_anchor": copy.deepcopy(common["candidate_anchor"]),
            "source_evidence": copy.deepcopy(common["source_evidence"]),
        }
        stage1_records.append(
            {
                "schema_version": "qwen_stage1_input_v1",
                "task": "CLASSIFY_REPORT_CONTEXT",
                **shared,
                "output_contract": {
                    "statement_type": [
                        "BALANCE_SHEET",
                        "INCOME_STATEMENT",
                        "CASH_FLOW_STATEMENT",
                        "NOTES",
                        "OTHER",
                        "UNKNOWN",
                    ],
                    "allow_abstain": True,
                    "require_evidence_token_ids": True,
                },
            }
        )
        for value in common["candidate_anchor"]["ordered_values"]:
            stage2_records.append(
                {
                    "schema_version": "qwen_stage2_input_v1",
                    "task": "RECOVER_TARGET_VALUE_PERIOD",
                    "target_value_index": value["value_index"],
                    **copy.deepcopy(shared),
                    "stage1_result_ref": {
                        "record_id": common["record_id"],
                        "required_at_runtime": True,
                        "note": "Insert only Qwen Stage 1 output for this record at inference time.",
                    },
                    "recovery_constraints": copy.deepcopy(common["recovery_constraints"]),
                    "output_contract": {
                        "required_fields": [
                            "target_value_index",
                            "source_column_ordinal",
                            "parent_header",
                            "child_header",
                            "canonical_period",
                            "evidence_token_ids",
                        ],
                        "allow_abstain": True,
                    },
                }
            )

    stage1_path = bench / "inputs" / "qwen_stage1_input.jsonl"
    stage2_path = bench / "inputs" / "qwen_stage2_input.jsonl"
    write_jsonl(stage1_path, stage1_records)
    write_jsonl(stage2_path, stage2_records)

    manifest_path = bench / "manifest.json"
    if manifest_path.exists():
        manifest = json.loads(manifest_path.read_text(encoding="utf-8-sig"))
        manifest.setdefault("counts", {})["qwen_stage1_records"] = len(stage1_records)
        manifest["counts"]["qwen_stage2_records"] = len(stage2_records)
        hashes = manifest.setdefault("artifact_sha256", {})
        hashes[stage1_path.relative_to(root).as_posix()] = sha256_file(stage1_path)
        hashes[stage2_path.relative_to(root).as_posix()] = sha256_file(stage2_path)
        with manifest_path.open("w", encoding="utf-8", newline="\n") as handle:
            json.dump(manifest, handle, ensure_ascii=False, indent=2)
            handle.write("\n")

    print(f"Created Qwen inputs: stage1={len(stage1_records)}, stage2={len(stage2_records)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
