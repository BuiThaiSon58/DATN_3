"""Gold-assisted selector audit on development records only; never runs the model."""

from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path


BENCHMARK_DIR = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))

from audit_v19_candidate_recall import period_recoverable_from_candidate_lines  # noqa: E402
from c2_core import build_stage2_payload, evidence_tokens  # noqa: E402


def read_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def main() -> int:
    seeds = {row["record_id"]: row for row in read_jsonl(BENCHMARK_DIR / "source" / "record_seeds.jsonl")}
    gold = {row["record_id"]: row for row in read_jsonl(BENCHMARK_DIR / "sealed" / "value_period_gold.jsonl")}
    inputs = {
        (row["record_id"], row["target_value_index"]): row
        for row in read_jsonl(BENCHMARK_DIR / "inputs" / "qwen_stage2_input.jsonl")
    }
    rows = []
    for record_id, seed in seeds.items():
        if seed["dataset_split"] != "dev" or record_id not in gold:
            continue
        for mapping in gold[record_id]["gold_value_period_mappings"]:
            value_index = mapping["value_index"]
            record = inputs.get((record_id, value_index))
            if record is None:
                continue
            payload = build_stage2_payload(record)
            lines = payload["source_evidence"]["target_child_header_candidate_lines"]
            supported = period_recoverable_from_candidate_lines(
                mapping["canonical_period"], lines, evidence_tokens(record)
            )
            rows.append({
                "record_id": record_id,
                "value_index": value_index,
                "source_pdf": seed["project_pdf_path"],
                "source_page": seed["source_page"],
                "gold_period": mapping["canonical_period"],
                "candidate_lines": lines,
                "period_recoverable_from_candidates": supported,
            })
    output_dir = BENCHMARK_DIR / "logs" / "c2" / "audit_v1_13_dev_selector"
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "selector_value_audit.jsonl").write_text(
        "".join(json.dumps(row, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n" for row in rows),
        encoding="utf-8",
    )
    failures = [row for row in rows if not row["period_recoverable_from_candidates"]]
    summary = {
        "schema_version": "c2_dev_selector_audit_v1",
        "scope": "DEVELOPMENT_ONLY",
        "record_count": len({row["record_id"] for row in rows}),
        "value_count": len(rows),
        "period_recoverable_count": len(rows) - len(failures),
        "period_not_recoverable_count": len(failures),
        "failure_by_pdf": dict(Counter(row["source_pdf"] for row in failures)),
    }
    (output_dir / "selector_audit_summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
