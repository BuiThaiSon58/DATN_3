#!/usr/bin/env python3
"""Normalize SG-STR or C2 predictions to one comparison output contract."""

from __future__ import annotations

import argparse
import json
import re
import unicodedata
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator, FormatChecker


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
BENCH = ROOT / "chunk" / "benchmark"
DEFAULT_INPUT = BENCH / "inputs" / "independent_method_comparison" / "common_source_input.jsonl"
SCHEMA = BENCH / "schemas" / "independent_temporal_method_output.schema.json"


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8-sig").splitlines() if line.strip()]


def write_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        "".join(json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n" for row in rows),
        encoding="utf-8",
    )


def fold(value: str) -> str:
    return " ".join(
        "".join(
            char for char in unicodedata.normalize("NFKD", value.lower())
            if not unicodedata.combining(char)
        ).split()
    )


def uses_document_context(raw_header: str) -> bool:
    return bool(re.search(
        r"\b(?:so cuoi ky|so dau nam|so dau ky|so cuoi nam truoc|ky nay|nam nay|ky truoc|nam truoc|cung ky nam truoc)\b",
        fold(raw_header),
    ))


def canonical_period(period: dict[str, Any]) -> dict[str, Any]:
    if period.get("type") == "POINT_IN_TIME":
        return {"type": "POINT_IN_TIME", "date": period["date"]}
    if period.get("type") in {"RANGE", "PERIOD_RANGE"}:
        return {"type": "RANGE", "start": period["start"], "end": period["end"]}
    raise ValueError(f"Unsupported period: {period}")


def intersects(a: dict[str, int], b: dict[str, int]) -> bool:
    return not (
        a["right"] <= b["left"] or a["left"] >= b["right"]
        or a["bottom"] <= b["top"] or a["top"] >= b["bottom"]
    )


def tokens_for_boxes(record: dict[str, Any], boxes: list[dict[str, int]]) -> list[str]:
    selected = []
    for line in record["source_evidence"]["ocr_lines"]:
        for word in line["raw_words"]:
            if any(intersects(word["bbox"], box) for box in boxes):
                selected.append(word["token_id"])
    return list(dict.fromkeys(selected))


def normalize_sgstr(
    common_rows: list[dict[str, Any]], predictions: list[dict[str, Any]]
) -> list[dict[str, Any]]:
    common_by_chunk = {row["chunk_id"]: row for row in common_rows}
    prediction_by_chunk = {row["chunk_id"]: row for row in predictions}
    if set(common_by_chunk) != set(prediction_by_chunk):
        raise ValueError("SG-STR/common chunk populations differ")
    output = []
    for chunk_id in sorted(common_by_chunk):
        common = common_by_chunk[chunk_id]
        prediction = prediction_by_chunk[chunk_id]
        e2 = prediction.get("e2") or {}
        mappings = []
        if e2.get("status") == "PASS":
            values = common["candidate_anchor"]["ordered_values"]
            for item in e2.get("alignment_evidence") or []:
                value_index = int(item["value_index"])
                child = item.get("child_header") or {}
                parent = item.get("parent_header") or {}
                child_box = child.get("bbox") or {
                    key: child.get(key) for key in ("left", "top", "right", "bottom")
                }
                parent_box = parent.get("scope_bbox") or {
                    key: parent.get(key) for key in ("left", "top", "right", "bottom")
                }
                boxes = [box for box in (parent_box, child_box) if all(isinstance(box.get(key), int) for key in ("left", "top", "right", "bottom"))]
                raw_parts = [str(parent.get("raw") or "").strip(), str(child.get("raw") or "").strip()]
                raw_header = " ".join(part for part in raw_parts if part)
                mappings.append({
                    "value_index": value_index,
                    "source_column_ordinal": int(values[value_index]["source_column_ordinal"]),
                    "raw_value": str(item["raw_value"]),
                    "canonical_period": canonical_period(item["period"]),
                    "raw_header_evidence": {
                        "raw_text": raw_header,
                        "evidence_token_ids": tokens_for_boxes(common, boxes),
                    },
                    "resolution_basis": (
                        "RAW_HEADER_PLUS_DOCUMENT_REPORTING_CONTEXT"
                        if child.get("resolution_source") == "VERIFIED_DOCUMENT_REPORTING_PERIOD"
                        or uses_document_context(raw_header)
                        else "RAW_HEADER_ONLY"
                    ),
                })
        expected = len(common["candidate_anchor"]["ordered_values"])
        complete = e2.get("status") == "PASS" and len(mappings) == expected
        output.append({
            "schema_version": "independent_temporal_method_output_v1",
            "record_id": common["record_id"],
            "chunk_id": chunk_id,
            "method": "SG_STR",
            "status": "COMPLETE" if complete else "ABSTAIN",
            "reason": None if complete else (e2.get("failure_reason") or "INCOMPLETE_ROW_MAPPING"),
            "value_period_mappings": mappings,
        })
    return output


def normalize_c2(
    common_rows: list[dict[str, Any]], predictions: list[dict[str, Any]]
) -> list[dict[str, Any]]:
    common_by_record = {row["record_id"]: row for row in common_rows}
    prediction_by_record = {row["record_id"]: row for row in predictions}
    if set(common_by_record) != set(prediction_by_record):
        raise ValueError("C2/common record populations differ")
    output = []
    for record_id in sorted(common_by_record):
        common = common_by_record[record_id]
        prediction = prediction_by_record[record_id]
        reconstruction = prediction.get("source_reconstruction") or {}
        mappings = []
        for item in reconstruction.get("value_period_mappings") or []:
            headers = [item.get("parent_header"), item.get("child_header")]
            headers = [header for header in headers if header]
            raw_header = " ".join(str(header.get("raw_text") or "").strip() for header in headers).strip()
            token_ids = list(dict.fromkeys(
                token_id for header in headers for token_id in header.get("evidence_token_ids") or []
            ))
            mappings.append({
                "value_index": int(item["value_index"]),
                "source_column_ordinal": int(item["source_column_ordinal"]),
                "raw_value": str(item["raw_value"]),
                "canonical_period": canonical_period(item["canonical_period"]),
                "raw_header_evidence": {"raw_text": raw_header, "evidence_token_ids": token_ids},
                "resolution_basis": (
                    "RAW_HEADER_PLUS_DOCUMENT_REPORTING_CONTEXT"
                    if uses_document_context(raw_header) else "RAW_HEADER_ONLY"
                ),
            })
        status = reconstruction.get("status")
        if status not in {"COMPLETE", "ABSTAIN", "FAILED"}:
            status = "FAILED"
        output.append({
            "schema_version": "independent_temporal_method_output_v1",
            "record_id": record_id,
            "chunk_id": common["chunk_id"],
            "method": "QWEN3_4B_C2",
            "status": status,
            "reason": reconstruction.get("reason"),
            "value_period_mappings": mappings,
        })
    return output


def validate(rows: list[dict[str, Any]]) -> None:
    schema = json.loads(SCHEMA.read_text(encoding="utf-8"))
    validator = Draft202012Validator(schema, format_checker=FormatChecker())
    errors = []
    for index, row in enumerate(rows, 1):
        errors.extend(f"row {index}: {error.message}" for error in validator.iter_errors(row))
    if errors:
        raise ValueError("Output schema validation failed:\n" + "\n".join(errors[:20]))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--method", choices=("sgstr", "c2"), required=True)
    parser.add_argument("--predictions", type=Path, required=True)
    parser.add_argument("--common-input", type=Path, default=DEFAULT_INPUT)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    common = read_jsonl(args.common_input)
    predictions = read_jsonl(args.predictions)
    rows = normalize_sgstr(common, predictions) if args.method == "sgstr" else normalize_c2(common, predictions)
    validate(rows)
    write_jsonl(args.output, rows)
    print(json.dumps({
        "method": args.method,
        "records": len(rows),
        "complete": sum(row["status"] == "COMPLETE" for row in rows),
        "abstain": sum(row["status"] == "ABSTAIN" for row in rows),
        "failed": sum(row["status"] == "FAILED" for row in rows),
        "output": str(args.output),
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
