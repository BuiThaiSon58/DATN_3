#!/usr/bin/env python3
"""Export one rendered C2 prompt for a development audit."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


C2_DIR = Path(__file__).resolve().parent
BENCHMARK_DIR = C2_DIR.parents[1]
if str(C2_DIR) not in sys.path:
    sys.path.insert(0, str(C2_DIR))

from c2_core import read_jsonl, render_stage2_prompt  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--record-id", required=True)
    parser.add_argument("--value-index", required=True, type=int)
    parser.add_argument("--stage1-log", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()

    stage2_records = read_jsonl(BENCHMARK_DIR / "inputs" / "qwen_stage2_input.jsonl")
    matches = [
        record
        for record in stage2_records
        if record["record_id"] == args.record_id
        and record["target_value_index"] == args.value_index
    ]
    if len(matches) != 1:
        raise ValueError(f"expected one Stage 2 record, found {len(matches)}")
    if not str(matches[0].get("benchmark_status", "")).startswith("DEVELOPMENT"):
        raise PermissionError("prompt export is restricted to development records")

    stage1_rows = read_jsonl(args.stage1_log)
    stage1_matches = [row for row in stage1_rows if row["record_id"] == args.record_id]
    if len(stage1_matches) != 1:
        raise ValueError(f"expected one Stage 1 result, found {len(stage1_matches)}")
    stage1_result = stage1_matches[0]["normalized_result"]

    template = (BENCHMARK_DIR / "configs/prompts/c2" / "stage2.txt").read_text(encoding="utf-8")
    prompt = render_stage2_prompt(template, matches[0], stage1_result)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(prompt, encoding="utf-8")
    metadata = {
        "record_id": args.record_id,
        "target_value_index": args.value_index,
        "stage1_result": stage1_result,
        "prompt_characters": len(prompt),
    }
    args.output.with_suffix(".metadata.json").write_text(
        json.dumps(metadata, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(args.output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

