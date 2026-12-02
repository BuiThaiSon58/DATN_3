from __future__ import annotations

import json
from pathlib import Path

from c2_core import build_stage1_payload, build_stage2_payload, normalize_stage2_response


ROOT = Path(__file__).resolve().parents[4]
INPUT_DIR = ROOT / "chunk" / "benchmark" / "inputs" / "independent_method_comparison"


def read_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def walk_keys(value):
    if isinstance(value, dict):
        for key, nested in value.items():
            yield key
            yield from walk_keys(nested)
    elif isinstance(value, list):
        for nested in value:
            yield from walk_keys(nested)


def test_shared_inputs_have_identical_population_and_no_period_labels() -> None:
    common = read_jsonl(INPUT_DIR / "common_source_input.jsonl")
    stage1 = read_jsonl(INPUT_DIR / "c2_stage1_input.jsonl")
    stage2 = read_jsonl(INPUT_DIR / "c2_stage2_input.jsonl")
    assert len(common) == len(stage1) == 435
    assert len(stage2) == 901
    assert {row["record_id"] for row in common} == {row["record_id"] for row in stage1}
    forbidden = {
        "evidence_periods", "period", "period_label", "column_headers",
        "raw_temporal_header", "header_groups", "composite_headers",
        "gold", "query", "sgstr_output",
    }
    assert not (forbidden & set(walk_keys(common)))


def test_model_payload_hides_control_identity_but_shares_document_context() -> None:
    stage1_record = read_jsonl(INPUT_DIR / "c2_stage1_input.jsonl")[0]
    stage2_record = read_jsonl(INPUT_DIR / "c2_stage2_input.jsonl")[0]
    payload1 = build_stage1_payload(stage1_record)
    payload2 = build_stage2_payload(stage2_record)
    serialized = json.dumps([payload1, payload2], ensure_ascii=False)
    assert stage1_record["record_id"] not in serialized
    assert stage1_record["chunk_id"] not in serialized
    assert "document_reporting_context" in payload1["source_evidence"]
    assert "document_reporting_context" in payload2["source_evidence"]
    assert payload2["source_evidence"]["document_reporting_context"]["allowed_use"] == (
        "RESOLVE_SOURCE_VISIBLE_RELATIVE_TEMPORAL_EXPRESSIONS_ONLY"
    )


def test_relative_header_is_valid_only_with_raw_header_citation() -> None:
    record = read_jsonl(INPUT_DIR / "c2_stage2_input.jsonl")[0]
    payload = build_stage2_payload(record)
    child_ids = payload["source_evidence"]["target_child_header_token_ids"]
    assert child_ids
    context = payload["source_evidence"]["document_reporting_context"]["reporting_period"]
    target = payload["source_evidence"]["target_geometry"]
    response = {
        "target_value_index": record["target_value_index"],
        "status": "MAPPED",
        "source_column_ordinal": target["source_column_ordinal"],
        "parent_header_token_ids": None,
        "child_header_token_ids": child_ids,
        "canonical_period": {"type": "POINT_IN_TIME", "date": context["end"]},
        "evidence_token_ids": child_ids,
        "reason_code": None,
    }
    result = normalize_stage2_response(json.dumps(response), record, 0)
    assert result["valid"], result.get("errors")

    response["child_header_token_ids"] = None
    response["evidence_token_ids"] = []
    rejected = normalize_stage2_response(json.dumps(response), record, 0)
    assert not rejected["valid"]

