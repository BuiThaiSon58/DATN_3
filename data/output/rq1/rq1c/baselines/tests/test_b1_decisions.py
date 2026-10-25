from __future__ import annotations

from types import SimpleNamespace

from baseline_common import CandidateBundle, RestrictedCandidate
from b1_ocr_temporal_rules import (
    _column_bounds,
    _has_structural_temporal_cue,
    _resolve_fragments,
    _resolve_with_point_scope,
    skip_non_table,
    value_mapping_failure,
)


B1_CONFIG = {
    "minimum_value_similarity": 0.75,
    "value_window_ambiguity_margin": 0.02,
}


def test_two_valid_header_assignments_abstain() -> None:
    fragments = [
        {"text": "Quý II 2026", "bbox": {}},
        {"text": "6 tháng đầu năm 2026", "bbox": {}},
    ]
    period, reason, _ = _resolve_fragments(fragments)
    assert period is None
    assert reason == "AMBIGUOUS_TEMPORAL_HEADER_ASSIGNMENT"


def test_missing_value_column_mapping_abstains() -> None:
    reason = value_mapping_failure(
        2,
        ["100"],
        [{"left": 10, "right": 20}],
        [1.0],
        [1.0],
        B1_CONFIG,
    )
    assert reason == "INCOMPLETE_VALUE_COLUMN_MAPPING"


def test_non_unique_value_column_mapping_abstains() -> None:
    reason = value_mapping_failure(
        1,
        ["100"],
        [{"left": 10, "right": 20}],
        [1.0],
        [1.0, 0.99],
        B1_CONFIG,
    )
    assert reason == "AMBIGUOUS_VALUE_COLUMN_MAPPING"


def test_ocr_word_box_left_width_schema_builds_columns() -> None:
    bounds = _column_bounds(
        [
            {"left": 100, "width": 40},
            {"left": 300, "width": 40},
        ],
        {"left": 0, "right": 500},
        500,
    )
    assert len(bounds) == 2
    assert bounds[0][1] == bounds[1][0]


def test_column_date_requires_explicit_source_point_scope() -> None:
    fragments = [{"text": "30/06/2026", "bbox": {}}]
    period, reason, _ = _resolve_with_point_scope(fragments, None)
    assert period is None
    assert reason == "DATE_WITHOUT_POINT_OR_DURATION_CUE"

    point_scope = {"text": "Tại ngày 30 tháng 6 năm 2026", "semantic": "POINT_IN_TIME"}
    period, reason, _ = _resolve_with_point_scope(fragments, point_scope)
    assert period is not None
    assert period["type"] == "POINT_IN_TIME"
    assert period["date"] == "2026-06-30"
    assert reason == "SOURCE_POINT_SCOPE_PLUS_COLUMN_DATE"


def test_point_scope_is_not_treated_as_a_leaf_column_header() -> None:
    assert not _has_structural_temporal_cue(SimpleNamespace(text="Tại ngày 30/06/2026"))
    assert _has_structural_temporal_cue(SimpleNamespace(text="Quý II kết thúc ngày"))


def test_non_table_is_skipped() -> None:
    candidate = RestrictedCandidate(
        chunk_id="text-1",
        document_id="doc",
        chunk_type="text",
        source_file="doc.pdf",
        source_page=1,
        source_bbox=None,
        row_label=None,
        table_title=None,
        raw_values=(),
    )
    record = skip_non_table(CandidateBundle(candidate, ()))
    assert record["decision"] == "SKIP"
    assert record["decision_reason"] == "UNSUPPORTED_NON_TABLE_CHUNK"
    assert record["predicted_period_keys"] is None

