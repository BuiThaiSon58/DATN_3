from __future__ import annotations

import json
from pathlib import Path

import pytest

from baseline_common import (
    BASELINE_DIR,
    assert_inference_path_allowed,
    load_restricted_candidates,
)


def test_forbidden_inference_paths_are_rejected(tmp_path: Path) -> None:
    forbidden = tmp_path / "data" / "gold" / "candidate_provenance.jsonl"
    with pytest.raises(PermissionError):
        assert_inference_path_allowed(forbidden)
    with pytest.raises(PermissionError):
        assert_inference_path_allowed(tmp_path / "rq1c_final_decisions.jsonl")


def test_restricted_loader_ignores_query_and_extracted_structure(tmp_path: Path) -> None:
    pool = tmp_path / "pool.jsonl"
    row = {
        "query_id": "QX",
        "query": "must not reach inference",
        "query_provenance": {"evidence_periods": [{"label": "2099-Q4"}]},
        "candidates": [{
            "chunk_id": "c1",
            "document_id": "d1",
            "chunk_type": "table_row",
            "source_file": "d1.pdf",
            "source_location": {"page": 1, "bbox": {"left": 1, "top": 2, "right": 3, "bottom": 4}},
            "context": {
                "row_label": "Doanh thu",
                "table_title": "Báo cáo",
                "column_headers": ["forbidden-header"],
                "header_groups": [{"forbidden": True}],
                "values": [{"raw_value": "100", "period": {"label": "forbidden-value-period"}}],
                "evidence_periods": [{"type": "YEAR", "label": "2026", "start": "2026-01-01", "end": "2026-12-31"}],
            },
        }],
    }
    pool.write_text(json.dumps(row, ensure_ascii=False) + "\n", encoding="utf-8")
    config = {
        "expected_unique_candidates": 1,
        "expected_table_candidates": 1,
        "expected_text_candidates": 0,
    }
    output = load_restricted_candidates(pool, config)
    restricted = output[0].inference
    assert restricted.raw_values == ("100",)
    serialized = repr(restricted)
    assert "forbidden-header" not in serialized
    assert "forbidden-value-period" not in serialized
    assert "2099-Q4" not in serialized


def test_inference_modules_do_not_reference_locked_prediction_interfaces() -> None:
    forbidden_tokens = (
        "align_header_value_period",
        "rq1c_source_evidence.jsonl",
        "rq1c_final_decisions.jsonl",
        "c7_child_parent_conflict",
        "c8_parent_group_coverage",
    )
    modules = (
        "shared_e1.py",
        "temporal_rules.py",
        "b1_ocr_temporal_rules.py",
        "run_baseline_inference.py",
    )
    for name in modules:
        source = (BASELINE_DIR / name).read_text(encoding="utf-8")
        assert not any(token in source for token in forbidden_tokens), name

