from __future__ import annotations

from baseline_common import CandidateBundle, RestrictedCandidate
from b2_table_structure_reparse import (
    build_header_paths,
    map_values_to_columns,
    reconstruct_header_cells,
    reconstruct_numeric_columns,
    skip_non_table,
)
from src.parsing.layout_parser import OCRLine
from src.schemas.models import OCRWord


NUMERIC_CONFIG = {
    "minimum_financial_digits": 4,
    "numeric_zone_start_ratio": 0.30,
    "right_edge_cluster_tolerance_ratio": 0.03,
    "minimum_support_rows": 3,
    "minimum_support_ratio": 0.25,
    "minimum_column_gap_ratio": 0.05,
    "source_value_alignment_tolerance_ratio": 0.06,
}

HEADER_CONFIG = {
    "maximum_parent_bands": 2,
    "parent_gap_ratio": 2.8,
    "cell_gap_height_ratio": 1.8,
    "cell_gap_page_ratio": 0.018,
    "leaf_alignment_tolerance_ratio": 0.08,
    "single_parent_expansion_ratio": 0.035,
    "context_line_limit": 14,
}


def word(text: str, left: int, top: int, width: int | None = None) -> OCRWord:
    return OCRWord(
        text=text,
        confidence=95.0,
        left=left,
        top=top,
        width=width if width is not None else max(20, len(text) * 10),
        height=24,
        block_num=1,
        par_num=1,
        line_num=1,
        word_num=1,
    )


def fixed_columns(centers: list[float]) -> list[dict[str, object]]:
    return [
        {
            "column_id": index,
            "center_x": center,
            "right_alignment_x": center + 50,
            "bounds": {"left": center - 70, "right": center + 70},
        }
        for index, center in enumerate(centers)
    ]


def band(index: int, words: list[OCRWord]) -> dict[str, object]:
    line = OCRLine(tuple(words))
    return {
        "line_index": index,
        "text": line.text,
        "bbox": {"left": line.left, "top": line.top, "right": line.right, "bottom": line.bottom},
        "words": [item.to_dict() for item in words],
    }


def test_two_column_point_dates_build_unique_paths() -> None:
    columns = fixed_columns([300.0, 700.0])
    bands = [band(0, [word("31/12/2026", 250, 100, 100), word("31/12/2025", 650, 100, 100)])]
    cells = reconstruct_header_cells(bands, columns=columns, page_width=1000, config=HEADER_CONFIG)
    paths = build_header_paths(columns, cells, {"text": "Tại ngày", "semantic": "POINT_IN_TIME"})
    assert [item["status"] for item in paths] == ["PASS", "PASS"]
    assert [item["canonical_period"]["date"] for item in paths] == ["2026-12-31", "2025-12-31"]


def test_four_columns_two_merged_parent_groups_reconstruct_q2_and_h1() -> None:
    columns = fixed_columns([150.0, 350.0, 650.0, 850.0])
    bands = [
        band(0, [
            word("Quý", 100, 50, 45), word("II", 152, 50, 20),
            word("kết", 180, 50, 35), word("thúc", 222, 50, 40), word("ngày", 270, 50, 45),
            word("Giai", 595, 50, 42), word("đoạn", 644, 50, 50),
            word("sáu", 701, 50, 35), word("tháng", 743, 50, 50),
            word("kết", 800, 50, 35), word("thúc", 842, 50, 40), word("ngày", 889, 50, 45),
        ]),
        band(1, [
            word("30/6/2026", 100, 100, 100), word("30/6/2025", 300, 100, 100),
            word("30/6/2026", 600, 100, 100), word("30/6/2025", 800, 100, 100),
        ]),
    ]
    cells = reconstruct_header_cells(bands, columns=columns, page_width=1000, config=HEADER_CONFIG)
    parents = [cell for cell in cells if cell["role"] == "TEMPORAL_PARENT"]
    assert [cell["span_column_ids"] for cell in parents] == [[0, 1], [2, 3]]
    paths = build_header_paths(columns, cells, None)
    assert [item["status"] for item in paths] == ["PASS"] * 4
    assert [item["canonical_period"]["label"] for item in paths] == [
        "2026-Q2", "2025-Q2", "2026-H1", "2025-H1",
    ]


def test_single_parent_only_covers_geometry_supported_columns() -> None:
    columns = fixed_columns([150.0, 350.0, 650.0, 850.0])
    bands = [
        band(0, [
            word("Quý", 100, 50, 45), word("II", 152, 50, 20),
            word("kết", 180, 50, 35), word("thúc", 222, 50, 40), word("ngày", 270, 50, 45),
        ]),
        band(1, [
            word("30/6/2026", 100, 100, 100), word("30/6/2025", 300, 100, 100),
            word("30/6/2026", 600, 100, 100), word("30/6/2025", 800, 100, 100),
        ]),
    ]
    cells = reconstruct_header_cells(bands, columns=columns, page_width=1000, config=HEADER_CONFIG)
    parent = next(cell for cell in cells if cell["role"] == "TEMPORAL_PARENT")
    assert parent["span_column_ids"] == [0, 1]
    paths = build_header_paths(columns, cells, None)
    assert [item["status"] for item in paths[:2]] == ["PASS", "PASS"]
    assert all(item["reason"] == "INCOMPLETE_PARENT_HEADER_COVERAGE" for item in paths[2:])


def test_shifted_leaf_header_within_geometry_tolerance_is_accepted() -> None:
    columns = fixed_columns([300.0, 700.0])
    bands = [band(0, [word("31/12/2026", 285, 100, 100), word("31/12/2025", 685, 100, 100)])]
    cells = reconstruct_header_cells(bands, columns=columns, page_width=1000, config=HEADER_CONFIG)
    paths = build_header_paths(columns, cells, {"text": "Tại ngày", "semantic": "POINT_IN_TIME"})
    assert all(item["status"] == "PASS" for item in paths)


def test_duplicate_values_across_rows_still_count_as_distinct_row_support() -> None:
    lines = [
        OCRLine((word("100000", 400, top, 100), word("200000", 700, top, 100)))
        for top in (200, 250, 300)
    ]
    result = reconstruct_numeric_columns(
        lines,
        table_bbox={"left": 0, "top": 100, "right": 900, "bottom": 400},
        first_data_row_top=150,
        expected_count=2,
        page_width=1000,
        config=NUMERIC_CONFIG,
    )
    assert result["status"] == "PASS"
    assert [column["support_row_count"] for column in result["columns"]] == [3, 3]


def test_duplicate_ocr_tokens_inside_one_row_do_not_split_columns() -> None:
    lines = []
    for top in (200, 250, 300):
        lines.append(OCRLine((
            word("100000", 400, top, 100), word("100000", 402, top, 98),
            word("200000", 700, top, 100), word("200000", 701, top, 99),
        )))
    result = reconstruct_numeric_columns(
        lines,
        table_bbox={"left": 0, "top": 100, "right": 900, "bottom": 400},
        first_data_row_top=150,
        expected_count=2,
        page_width=1000,
        config=NUMERIC_CONFIG,
    )
    assert result["status"] == "PASS"
    assert len(result["columns"]) == 2
    assert [column["support_row_count"] for column in result["columns"]] == [3, 3]


def test_competing_header_paths_abstain() -> None:
    columns = fixed_columns([300.0])
    cells = [
        {"cell_id": "a", "band_index": 0, "text": "Quý II kết thúc ngày", "bbox": {},
         "role": "TEMPORAL_PARENT", "span_column_ids": [0]},
        {"cell_id": "b", "band_index": 0, "text": "6 tháng kết thúc ngày", "bbox": {},
         "role": "TEMPORAL_PARENT", "span_column_ids": [0]},
        {"cell_id": "d", "band_index": 1, "text": "30/6/2026", "bbox": {},
         "role": "TEMPORAL_LEAF", "span_column_ids": [0]},
    ]
    path = build_header_paths(columns, cells, None)[0]
    assert path["status"] == "ABSTAIN"
    assert path["reason"] == "AMBIGUOUS_HEADER_PATH"


def test_incomplete_ocr_parent_and_no_temporal_cue_abstain() -> None:
    columns = fixed_columns([300.0])
    incomplete = [
        {"cell_id": "p", "band_index": 0, "text": "kết thúc ngày", "bbox": {},
         "role": "TEMPORAL_PARENT", "span_column_ids": [0]},
        {"cell_id": "d", "band_index": 1, "text": "30/6/2026", "bbox": {},
         "role": "TEMPORAL_LEAF", "span_column_ids": [0]},
    ]
    path = build_header_paths(columns, incomplete, None)[0]
    assert path["status"] == "ABSTAIN"
    assert path["reason"] == "END_DATE_WITHOUT_DURATION_SEMANTICS"

    bare = [
        {"cell_id": "d", "band_index": 0, "text": "30/6/2026", "bbox": {},
         "role": "TEMPORAL_LEAF", "span_column_ids": [0]},
    ]
    path = build_header_paths(columns, bare, None)[0]
    assert path["status"] == "ABSTAIN"
    assert path["reason"] == "DATE_WITHOUT_POINT_OR_DURATION_CUE"


def test_value_mapping_requires_unique_complete_column_paths() -> None:
    candidate = RestrictedCandidate(
        chunk_id="t1", document_id="d", chunk_type="table_row", source_file="d.pdf",
        source_page=1, source_bbox=None, row_label="row", table_title="table",
        raw_values=("100", "100"),
    )
    selected = {
        "source_values": ["100", "100"],
        "source_value_bboxes": [
            {"left": 400, "width": 100}, {"left": 700, "width": 100},
        ],
    }
    columns = fixed_columns([400.0, 700.0])
    for column in columns:
        column["right_alignment_x"] = float(column["center_x"]) + 50
    period = {"type": "POINT_IN_TIME", "label": "2026-12-31", "date": "2026-12-31"}
    paths = [
        {"column_id": index, "status": "PASS", "reason": "ok", "path_cells": [], "canonical_period": period}
        for index in range(2)
    ]
    mappings, reason = map_values_to_columns(
        candidate, selected, columns, paths, page_width=1000, alignment_tolerance_ratio=0.06,
    )
    assert reason is None
    assert [item["column_id"] for item in mappings] == [0, 1]


def test_non_table_candidate_is_skipped() -> None:
    candidate = RestrictedCandidate(
        chunk_id="text-1", document_id="d", chunk_type="text", source_file="d.pdf",
        source_page=1, source_bbox=None, row_label=None, table_title=None, raw_values=(),
    )
    decision, intermediate = skip_non_table(CandidateBundle(candidate, ()))
    assert decision["decision"] == "SKIP"
    assert intermediate["status"] == "SKIP"

