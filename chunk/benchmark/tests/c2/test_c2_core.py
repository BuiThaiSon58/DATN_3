from __future__ import annotations

import json
from copy import deepcopy
from pathlib import Path

import pytest

from c2_core import (
    aggregate_record_output,
    build_stage1_payload,
    build_stage2_payload,
    normalize_stage1_response,
    normalize_stage2_response,
    render_stage1_prompt,
    render_stage2_prompt,
    validate_final_output,
    vote_stage2_samples,
)


def bbox(left: int, top: int, right: int, bottom: int) -> dict[str, int]:
    return {"left": left, "top": top, "right": right, "bottom": bottom}


def stage1_record() -> dict:
    return {
        "schema_version": "qwen_stage1_input_v1",
        "task": "CLASSIFY_REPORT_CONTEXT",
        "record_id": "R900001",
        "benchmark_status": "DEVELOPMENT_PENDING_GOLD",
        "candidate_anchor": {
            "row_label": "Doanh thu",
            "row_code": "01",
            "raw_unit": "VND",
            "row_bbox": bbox(50, 300, 580, 340),
            "ordered_values": [
                {"value_index": 0, "raw_value": "1.000", "source_bbox": bbox(300, 300, 380, 340)},
                {"value_index": 1, "raw_value": "1.000", "source_bbox": bbox(500, 300, 580, 340)},
            ],
        },
        "source_evidence": {
            "localization_mode": "CANONICAL_CHUNK_GEOMETRY",
            "page": {"width": 600, "height": 800, "coordinate_system": "RENDER_PIXELS_TOP_LEFT_ORIGIN"},
            "evidence_window_bbox": bbox(0, 0, 600, 350),
            "ocr_lines": [
                {
                    "evidence_id": "L001",
                    "text": "Kỳ 3 tháng kết thúc ngày",
                    "bbox": bbox(280, 100, 580, 130),
                    "raw_words": [
                        {"token_id": "L001_T001", "text": "Kỳ", "bbox": bbox(280, 100, 310, 130)},
                        {"token_id": "L001_T002", "text": "3", "bbox": bbox(315, 100, 325, 130)},
                        {"token_id": "L001_T003", "text": "tháng", "bbox": bbox(330, 100, 380, 130)},
                    ],
                },
                {
                    "evidence_id": "L002",
                    "text": "31/03/2026 31/03/2025",
                    "bbox": bbox(300, 150, 580, 180),
                    "raw_words": [
                        {"token_id": "L002_T001", "text": "31/03/2026", "bbox": bbox(300, 150, 380, 180)},
                        {"token_id": "L002_T002", "text": "31/03/2025", "bbox": bbox(500, 150, 580, 180)},
                    ],
                },
                {
                    "evidence_id": "L003",
                    "text": "Báo cáo kết quả hoạt động kinh doanh",
                    "bbox": bbox(50, 20, 400, 50),
                    "raw_words": [
                        {"token_id": "L003_T001", "text": "Báo", "bbox": bbox(50, 20, 90, 50)},
                        {"token_id": "L003_T002", "text": "cáo", "bbox": bbox(95, 20, 130, 50)},
                    ],
                },
            ],
        },
        "output_contract": {
            "statement_type": [
                "BALANCE_SHEET", "INCOME_STATEMENT", "CASH_FLOW_STATEMENT",
                "NOTES", "OTHER", "UNKNOWN",
            ],
            "allow_abstain": True,
            "require_evidence_token_ids": True,
        },
    }


def stage2_record(value_index: int = 0) -> dict:
    base = stage1_record()
    base.update({
        "schema_version": "qwen_stage2_input_v1",
        "task": "RECOVER_TARGET_VALUE_PERIOD",
        "target_value_index": value_index,
        "stage1_result_ref": {"record_id": base["record_id"], "required_at_runtime": True},
        "recovery_constraints": {
            "map_every_value_exactly_once": True,
            "require_unique_numeric_column": True,
            "require_source_evidence_ids": True,
            "allowed_period_types": ["POINT_IN_TIME", "RANGE"],
            "allow_abstain": True,
            "do_not_use_query_period": True,
        },
        "output_contract": {
            "required_fields": [
                "target_value_index", "source_column_ordinal", "parent_header",
                "child_header", "canonical_period", "evidence_token_ids",
            ],
            "allow_abstain": True,
        },
    })
    return base


def mapped_json(value_index: int = 0, year: int = 2026, ordinal: int | None = None) -> str:
    if ordinal is None:
        ordinal = value_index
    child = "L002_T001" if value_index == 0 else "L002_T002"
    return json.dumps({
        "target_value_index": value_index,
        "status": "MAPPED",
        "source_column_ordinal": ordinal,
        "parent_header_token_ids": ["L001_T001", "L001_T002", "L001_T003"],
        "child_header_token_ids": [child],
        "canonical_period": {
            "type": "RANGE",
            "start": f"{year}-01-01",
            "end": f"{year}-03-31",
        },
        "evidence_token_ids": ["L001_T001", "L001_T002", "L001_T003", child],
        "reason_code": None,
    })


def abstain_json(value_index: int, reason: str = "MISSING_TEMPORAL_HEADER") -> str:
    return json.dumps({
        "target_value_index": value_index,
        "status": "ABSTAIN",
        "source_column_ordinal": None,
        "parent_header_token_ids": None,
        "child_header_token_ids": None,
        "canonical_period": None,
        "evidence_token_ids": [],
        "reason_code": reason,
    })


def test_prompt_payload_uses_allowlist_and_hides_control_metadata() -> None:
    s1 = stage1_record()
    s2 = stage2_record()
    payload1 = build_stage1_payload(s1)
    payload2 = build_stage2_payload(s2)
    assert set(payload1) == {"candidate_anchor", "source_evidence"}
    assert set(payload2) == {
        "target_value_index",
        "candidate_anchor",
        "source_evidence",
    }
    assert "output_contract" not in payload1
    assert "output_contract" not in payload2
    assert "recovery_constraints" not in payload2
    assert "source_geometry_view" not in payload2
    assert "record_id" not in payload1
    assert "benchmark_status" not in payload1
    assert "stage1_result_ref" not in payload2
    prompt1 = render_stage1_prompt("{{PAYLOAD_JSON}}", s1)
    prompt2 = render_stage2_prompt(
        "{{STAGE1_JSON}}\n{{PAYLOAD_JSON}}",
        s2,
        {
            "status": "DETERMINED",
            "statement_type": "INCOME_STATEMENT",
            "evidence_token_ids": ["L999_T999"],
            "reason_code": None,
        },
    )
    assert "DEVELOPMENT_PENDING_GOLD" not in prompt1
    assert "R900001" not in prompt1
    assert "DEVELOPMENT_PENDING_GOLD" not in prompt2
    assert "L999_T999" not in prompt2
    assert '"statement_type":"INCOME_STATEMENT"' in prompt2
    assert [line["evidence_id"] for line in payload2["source_evidence"]["ocr_lines"]] == [
        "L001", "L002"
    ]
    first_date = payload2["source_evidence"]["ocr_lines"][1]["raw_words"][0]
    assert first_date["candidate_numeric_column_ordinals"] == [0]
    assert payload2["source_evidence"]["target_child_header_token_ids"] == [
        "L001_T001", "L001_T002", "L001_T003", "L002_T001"
    ]
    assert [
        item["evidence_id"]
        for item in payload2["source_evidence"]["target_child_header_candidate_lines"]
    ] == ["L001", "L002"]
    assert payload2["source_evidence"]["target_child_header_candidate_lines"][1]["text"] == "31/03/2026"


def test_payload_guard_rejects_forbidden_nested_field() -> None:
    record = stage1_record()
    record["candidate_anchor"]["query_period"] = "2026-Q1"
    with pytest.raises(PermissionError):
        build_stage1_payload(record)


def test_stage1_requires_real_token_evidence() -> None:
    record = stage1_record()
    good = normalize_stage1_response(json.dumps({
        "status": "DETERMINED",
        "statement_type": "INCOME_STATEMENT",
        "evidence_token_ids": ["L003_T001", "L003_T002"],
        "reason_code": None,
    }), record)
    assert good["status"] == "DETERMINED"
    bad = normalize_stage1_response(json.dumps({
        "status": "DETERMINED",
        "statement_type": "INCOME_STATEMENT",
        "evidence_token_ids": ["L999_T999"],
        "reason_code": None,
    }), record)
    assert bad["status"] == "FAILED"


def test_stage2_accepts_grounded_range_and_preserves_duplicate_raw_values() -> None:
    first = normalize_stage2_response(mapped_json(0, 2026), stage2_record(0), 0)
    second = normalize_stage2_response(mapped_json(1, 2025), stage2_record(1), 0)
    assert first["valid"] and second["valid"]
    assert first["mapping"]["value_index"] == 0
    assert second["mapping"]["value_index"] == 1


def test_stage2_rejects_unknown_evidence_and_wrong_column() -> None:
    unknown = json.loads(mapped_json())
    unknown["child_header_token_ids"] = ["L999_T999"]
    unknown["evidence_token_ids"].append("L999_T999")
    result = normalize_stage2_response(json.dumps(unknown), stage2_record(0), 0)
    assert not result["valid"]
    wrong_column = normalize_stage2_response(mapped_json(0, 2026, ordinal=1), stage2_record(0), 0)
    assert not wrong_column["valid"]


def test_stage2_rejects_hallucinated_date_not_present_in_evidence() -> None:
    value = json.loads(mapped_json())
    value["canonical_period"] = {"type": "POINT_IN_TIME", "date": "2099-12-31"}
    result = normalize_stage2_response(json.dumps(value), stage2_record(0), 0)
    assert not result["valid"]
    assert any("not supported" in error for error in result["errors"])


def test_stage2_rejects_degenerate_range_from_single_date() -> None:
    value = json.loads(mapped_json())
    value["canonical_period"] = {
        "type": "RANGE",
        "start": "2026-03-31",
        "end": "2026-03-31",
    }
    result = normalize_stage2_response(json.dumps(value), stage2_record(0), 0)
    assert not result["valid"]
    assert any("range start must be before end" in error for error in result["errors"])


def test_stage2_rejects_point_when_nearby_header_has_range_semantics() -> None:
    value = json.loads(mapped_json())
    value["canonical_period"] = {"type": "POINT_IN_TIME", "date": "2026-03-31"}
    result = normalize_stage2_response(json.dumps(value), stage2_record(0), 0)
    assert not result["valid"]
    assert result["failure_category"] == "POINT_SEMANTICS_UNSUPPORTED"


def test_stage2_rejects_point_when_adjacent_candidate_lines_contain_two_dates() -> None:
    record = stage2_record(0)
    record["source_evidence"]["ocr_lines"][0] = {
        "evidence_id": "L001",
        "text": "01/01/2026",
        "bbox": bbox(300, 100, 380, 130),
        "raw_words": [
            {"token_id": "L001_T001", "text": "01/01/2026", "bbox": bbox(300, 100, 380, 130)}
        ],
    }
    value = json.loads(mapped_json())
    value["parent_header_token_ids"] = None
    value["child_header_token_ids"] = ["L001_T001"]
    value["evidence_token_ids"] = ["L001_T001"]
    value["canonical_period"] = {"type": "POINT_IN_TIME", "date": "2026-01-01"}
    result = normalize_stage2_response(json.dumps(value), record, 0)
    assert not result["valid"]
    assert result["failure_category"] == "POINT_SEMANTICS_UNSUPPORTED"


def test_stage2_accepts_point_with_explicit_point_context() -> None:
    record = stage2_record(0)
    point_line = record["source_evidence"]["ocr_lines"][0]
    point_line["text"] = "Tại ngày"
    point_line["raw_words"] = [
        {"token_id": "L001_T001", "text": "Tại", "bbox": bbox(300, 100, 335, 130)},
        {"token_id": "L001_T002", "text": "ngày", "bbox": bbox(340, 100, 380, 130)},
    ]
    value = json.loads(mapped_json())
    value["parent_header_token_ids"] = ["L001_T001", "L001_T002"]
    value["evidence_token_ids"] = ["L001_T001", "L001_T002", "L002_T001"]
    value["canonical_period"] = {"type": "POINT_IN_TIME", "date": "2026-03-31"}
    result = normalize_stage2_response(json.dumps(value), record, 0)
    assert result["valid"]


def test_thang_du_row_is_not_a_temporal_candidate() -> None:
    record = stage2_record(0)
    record["source_evidence"]["ocr_lines"].append({
        "evidence_id": "L004",
        "text": "Thặng dư vốn cổ phần 412 (210,000,000) (210,000,000)",
        "bbox": bbox(50, 220, 580, 250),
        "raw_words": [
            {"token_id": "L004_T001", "text": "Thặng", "bbox": bbox(50, 220, 100, 250)},
            {"token_id": "L004_T002", "text": "(210,000,000)", "bbox": bbox(300, 220, 380, 250)},
            {"token_id": "L004_T003", "text": "(210,000,000)", "bbox": bbox(500, 220, 580, 250)},
        ],
    })
    payload = build_stage2_payload(record)
    assert "L004" not in {
        line["evidence_id"] for line in payload["source_evidence"]["ocr_lines"]
    }
    assert not any(
        token_id.startswith("L004_")
        for token_id in payload["source_evidence"]["target_child_header_token_ids"]
    )


def test_temporal_row_label_does_not_promote_numeric_values_to_header_tokens() -> None:
    record = stage2_record(1)
    record["source_evidence"]["ocr_lines"].append({
        "evidence_id": "L004",
        "text": "Giá trị hao mòn lũy kế 242 (164,317,511,558) (159,901,824,949)",
        "bbox": bbox(50, 220, 580, 250),
        "raw_words": [
            {"token_id": "L004_T001", "text": "lũy", "bbox": bbox(50, 220, 90, 250)},
            {"token_id": "L004_T002", "text": "kế", "bbox": bbox(95, 220, 120, 250)},
            {"token_id": "L004_T003", "text": "(164,317,511,558)", "bbox": bbox(300, 220, 380, 250)},
            {"token_id": "L004_T004", "text": "(159,901,824,949)", "bbox": bbox(500, 220, 580, 250)},
        ],
    })
    payload = build_stage2_payload(record)
    assert payload["source_evidence"]["target_child_header_token_ids"] == ["L002_T002"]


def test_parent_child_header_supports_year_to_date_range() -> None:
    record = stage2_record(1)
    record["source_evidence"]["ocr_lines"][0] = {
        "evidence_id": "L001",
        "text": "Lũy kế từ đầu năm đến ngày",
        "bbox": bbox(280, 100, 580, 130),
        "raw_words": [
            {"token_id": "L001_T001", "text": "Lũy", "bbox": bbox(280, 100, 315, 130)},
            {"token_id": "L001_T002", "text": "kế", "bbox": bbox(320, 100, 345, 130)},
            {"token_id": "L001_T003", "text": "đầu", "bbox": bbox(350, 100, 385, 130)},
            {"token_id": "L001_T004", "text": "năm", "bbox": bbox(390, 100, 425, 130)},
            {"token_id": "L001_T005", "text": "đến", "bbox": bbox(430, 100, 465, 130)},
            {"token_id": "L001_T006", "text": "ngày", "bbox": bbox(470, 100, 510, 130)},
        ],
    }
    value = json.loads(mapped_json(1, 2025))
    value["parent_header_token_ids"] = [f"L001_T00{i}" for i in range(1, 7)]
    value["child_header_token_ids"] = ["L002_T002"]
    value["evidence_token_ids"] = value["parent_header_token_ids"] + ["L002_T002"]
    value["canonical_period"] = {
        "type": "RANGE",
        "start": "2025-01-01",
        "end": "2025-03-31",
    }
    result = normalize_stage2_response(json.dumps(value), record, 0)
    assert result["valid"]


def test_far_page_period_is_not_joined_to_nearest_column_header() -> None:
    record = stage2_record(1)
    record["source_evidence"]["ocr_lines"].append({
        "evidence_id": "L000",
        "text": "QuÃ½ 1/2026",
        "bbox": bbox(500, 20, 580, 50),
        "raw_words": [
            {"token_id": "L000_T001", "text": "QuÃ½", "bbox": bbox(500, 20, 530, 50)},
            {"token_id": "L000_T002", "text": "1/2026", "bbox": bbox(535, 20, 580, 50)},
        ],
    })
    payload = build_stage2_payload(record)
    assert payload["source_evidence"]["target_child_header_token_ids"] == ["L002_T002"]
    assert [
        item["evidence_id"]
        for item in payload["source_evidence"]["target_child_header_candidate_lines"]
    ] == ["L002"]


def test_stage2_period_must_be_supported_by_header_not_extra_evidence() -> None:
    record = stage2_record(1)
    value = json.loads(mapped_json(1, 2025))
    value["canonical_period"] = {
        "type": "RANGE",
        "start": "2026-01-01",
        "end": "2026-03-31",
    }
    value["evidence_token_ids"].extend(["L002_T001"])
    result = normalize_stage2_response(json.dumps(value), record, 0)
    assert not result["valid"]
    assert result["failure_category"] == "TEMPORAL_NORMALIZATION_UNSUPPORTED"


def test_stage2_rejects_header_below_target_row() -> None:
    record = stage2_record(0)
    record["source_evidence"]["ocr_lines"][1]["raw_words"][0]["bbox"] = bbox(300, 500, 380, 530)
    result = normalize_stage2_response(mapped_json(), record, 0)
    assert not result["valid"]
    assert any("not above" in error for error in result["errors"])


def test_stage2_accepts_explicit_abstention_for_missing_header() -> None:
    result = normalize_stage2_response(abstain_json(0), stage2_record(0), 0)
    assert result["valid"]
    assert result["decision"] == "ABSTAIN"


def test_invalid_json_is_technical_invalid_sample() -> None:
    result = normalize_stage2_response("not-json", stage2_record(0), 0)
    assert not result["valid"]
    assert result["reason_code"] == "INVALID_JSON"


def test_majority_vote_selects_an_existing_complete_mapping() -> None:
    record = stage2_record(0)
    samples = [
        normalize_stage2_response(mapped_json(0, 2026), record, 0),
        normalize_stage2_response(mapped_json(0, 2026), record, 1),
        normalize_stage2_response(abstain_json(0), record, 2),
    ]
    vote = vote_stage2_samples(samples)
    assert vote["status"] == "MAPPED"
    assert vote["agreement"] == "MAJORITY"
    assert vote["selected_sample_index"] in {0, 1}


def test_three_distinct_mappings_are_disputed_not_field_merged() -> None:
    record = stage2_record(0)
    samples = [
        normalize_stage2_response(mapped_json(0, 2026), record, 0),
        normalize_stage2_response(mapped_json(0, 2025), record, 1),
        normalize_stage2_response(abstain_json(0), record, 2),
    ]
    vote = vote_stage2_samples(samples)
    assert vote["status"] == "ABSTAIN"
    assert vote["reason_code"] == "DISPUTED_SAMPLES"
    assert vote["mapping"] is None


def test_one_valid_sample_and_two_invalid_samples_is_failed() -> None:
    record = stage2_record(0)
    valid = normalize_stage2_response(mapped_json(), record, 0)
    invalid1 = normalize_stage2_response("bad", record, 1)
    invalid2 = normalize_stage2_response("also bad", record, 2)
    vote = vote_stage2_samples([valid, invalid1, invalid2])
    assert vote["status"] == "FAILED"


def test_semantically_invalid_grounding_becomes_abstain_not_failed() -> None:
    record = stage2_record(0)
    invalid_samples = []
    for index in range(3):
        value = json.loads(mapped_json())
        value["child_header_token_ids"] = ["L002_T002"]
        value["evidence_token_ids"] = ["L002_T002"]
        invalid_samples.append(normalize_stage2_response(json.dumps(value), record, index))
    vote = vote_stage2_samples(invalid_samples)
    assert vote["status"] == "ABSTAIN"
    assert vote["reason_code"] == "INVALID_SOURCE_GROUNDING"


def test_partial_row_uses_abstain_and_keeps_valid_mapping() -> None:
    s1 = stage1_record()
    stage1_result = {
        "status": "DETERMINED",
        "statement_type": "INCOME_STATEMENT",
        "evidence_token_ids": ["L003_T001"],
        "reason_code": None,
    }
    value0 = stage2_record(0)
    samples0 = [normalize_stage2_response(mapped_json(0, 2026), value0, i) for i in range(3)]
    value1 = stage2_record(1)
    samples1 = [normalize_stage2_response(abstain_json(1), value1, i) for i in range(3)]
    output = aggregate_record_output(
        s1,
        stage1_result,
        [
            {"target_value_index": 0, "input_record": value0, "samples": samples0, "vote": vote_stage2_samples(samples0)},
            {"target_value_index": 1, "input_record": value1, "samples": samples1, "vote": vote_stage2_samples(samples1)},
        ],
        {"run_id": "test"},
        {"stage2": {"sample_count": 3}},
    )
    assert output["source_reconstruction"]["status"] == "ABSTAIN"
    assert len(output["source_reconstruction"]["value_period_mappings"]) == 1
    assert output["source_reconstruction"]["value_period_mappings"][0]["raw_value"] == "1.000"
    schema = Path(__file__).resolve().parents[2] / "schemas" / "temporal_recovery_output.schema.json"
    assert validate_final_output(output, schema) == []


def test_complete_output_requires_all_values() -> None:
    s1 = stage1_record()
    stage1_result = {
        "status": "DETERMINED",
        "statement_type": "INCOME_STATEMENT",
        "evidence_token_ids": ["L003_T001"],
        "reason_code": None,
    }
    runs = []
    for value_index, year in ((0, 2026), (1, 2025)):
        record = stage2_record(value_index)
        samples = [normalize_stage2_response(mapped_json(value_index, year), record, i) for i in range(3)]
        runs.append({
            "target_value_index": value_index,
            "input_record": record,
            "samples": samples,
            "vote": vote_stage2_samples(samples),
        })
    output = aggregate_record_output(s1, stage1_result, runs, {}, {})
    assert output["source_reconstruction"]["status"] == "COMPLETE"
    assert {item["value_index"] for item in output["source_reconstruction"]["value_period_mappings"]} == {0, 1}
    assert output["validation"]["unique_column_mapping"] is True


def test_complete_output_supports_four_values() -> None:
    s1 = stage1_record()
    # Expand the synthetic record only; no held-out record is used to develop C2.
    s1["source_evidence"]["page"]["width"] = 1200
    s1["source_evidence"]["evidence_window_bbox"]["right"] = 1200
    s1["candidate_anchor"]["row_bbox"]["right"] = 1100
    s1["source_evidence"]["ocr_lines"][0]["bbox"]["right"] = 1100
    for value_index in (2, 3):
        left = 700 + (value_index - 2) * 200
        s1["candidate_anchor"]["ordered_values"].append({
            "value_index": value_index,
            "raw_value": f"{value_index + 1}.000",
            "source_bbox": bbox(left, 300, left + 80, 330),
        })
    stage1_result = {
        "status": "DETERMINED",
        "statement_type": "INCOME_STATEMENT",
        "evidence_token_ids": ["L003_T001"],
        "reason_code": None,
    }
    runs = []
    for value_index, year in enumerate((2026, 2025, 2024, 2023)):
        value_record = deepcopy(s1)
        value_record["target_value_index"] = value_index
        child_id = f"L002_T{value_index + 1:03d}"
        if value_index >= 2:
            value_record["source_evidence"]["ocr_lines"][1]["raw_words"].append({
                "token_id": child_id,
                "text": f"31/03/{year}",
                "bbox": bbox(700 + (value_index - 2) * 200, 150, 780 + (value_index - 2) * 200, 180),
            })
            value_record["source_evidence"]["ocr_lines"][1]["text"] += f" 31/03/{year}"
            value_record["source_evidence"]["ocr_lines"][1]["bbox"]["right"] = 980
        response = json.dumps({
            "target_value_index": value_index,
            "status": "MAPPED",
            "source_column_ordinal": value_index,
            "parent_header_token_ids": ["L001_T001", "L001_T002", "L001_T003"],
            "child_header_token_ids": [child_id],
            "canonical_period": {"type": "RANGE", "start": f"{year}-01-01", "end": f"{year}-03-31"},
            "evidence_token_ids": ["L001_T001", "L001_T002", "L001_T003", child_id],
            "reason_code": None,
        })
        samples = [normalize_stage2_response(response, value_record, i) for i in range(3)]
        runs.append({
            "target_value_index": value_index,
            "input_record": value_record,
            "samples": samples,
            "vote": vote_stage2_samples(samples),
        })
    output = aggregate_record_output(s1, stage1_result, runs, {}, {})
    assert output["source_reconstruction"]["status"] == "COMPLETE"
    assert {item["value_index"] for item in output["source_reconstruction"]["value_period_mappings"]} == {0, 1, 2, 3}


def test_unique_column_mapping_is_computed_from_emitted_mappings() -> None:
    s1 = stage1_record()
    stage1_result = {
        "status": "DETERMINED",
        "statement_type": "INCOME_STATEMENT",
        "evidence_token_ids": ["L003_T001"],
        "reason_code": None,
    }
    runs = []
    for value_index, year in ((0, 2026), (1, 2025)):
        record = stage2_record(value_index)
        samples = [normalize_stage2_response(mapped_json(value_index, year), record, i) for i in range(3)]
        vote = vote_stage2_samples(samples)
        if value_index == 1:
            vote = deepcopy(vote)
            vote["mapping"]["source_column_ordinal"] = 0
        runs.append({
            "target_value_index": value_index,
            "input_record": record,
            "samples": samples,
            "vote": vote,
        })
    output = aggregate_record_output(s1, stage1_result, runs, {}, {})
    assert output["validation"]["unique_column_mapping"] is False


def test_prompt_contains_no_default_point_rule() -> None:
    prompt = (Path(__file__).resolve().parents[2] / "configs/prompts/c2" / "stage2.txt").read_text(encoding="utf-8")
    assert "Không mặc định ngày đơn lẻ là POINT_IN_TIME" in prompt
    assert "Không suy ngày bắt đầu" in prompt
