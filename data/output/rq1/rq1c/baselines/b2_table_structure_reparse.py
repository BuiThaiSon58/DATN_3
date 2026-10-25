"""B2: source-only OCR table-structure reparse for temporal provenance.

This is a conditional baseline: source row/table localization is supplied by
the sanitized shared E1 adapter. B2 independently reconstructs numeric columns,
header cells, cell spans, and per-column header paths from raw OCR geometry.
"""

from __future__ import annotations

import math
import re
import time
import unicodedata
from collections import defaultdict
from statistics import median
from typing import Any, Iterable, Mapping

from baseline_common import (
    CandidateBundle,
    RestrictedCandidate,
    canonical_period_keys,
    json_period_keys,
)
from shared_e1 import bbox_dict, locate_source_row
from temporal_rules import DATE_RE, recognize_temporal_text
from src.parsing.layout_parser import OCRLine
from src.parsing.table_region_detector import is_financial_value
from src.schemas.models import OCRWord
from src.utils.provenance_matching import period_key


METHOD = "b2_table_structure_reparse"
PROTOCOL = "conditional_shared_E1_localization"


def fold_text(value: str) -> str:
    normalized = unicodedata.normalize("NFD", value.casefold().replace("đ", "d").replace("Ä‘", "d"))
    without_marks = "".join(
        character for character in normalized
        if unicodedata.category(character) != "Mn"
    )
    return re.sub(r"[^a-z0-9]+", " ", without_marks).strip()


def _word_bbox(word: OCRWord) -> dict[str, int]:
    return {
        "left": word.left,
        "top": word.top,
        "right": word.right,
        "bottom": word.bottom,
    }


def _box_center_x(box: Mapping[str, Any]) -> float:
    left = float(box["left"])
    right = float(box["right"]) if box.get("right") is not None else left + float(box["width"])
    return (left + right) / 2


def _box_right(box: Mapping[str, Any]) -> float:
    left = float(box["left"])
    return float(box["right"]) if box.get("right") is not None else left + float(box["width"])


def _base_record(candidate: RestrictedCandidate) -> dict[str, Any]:
    return {
        "chunk_id": candidate.chunk_id,
        "method": METHOD,
        "protocol": PROTOCOL,
        "source_file": candidate.source_file,
        "source_page": candidate.source_page,
    }


def _finish(
    bundle: CandidateBundle,
    *,
    decision: str,
    reason: str,
    predicted_periods: list[dict[str, Any]] | None,
    compact_mappings: list[dict[str, Any]],
    intermediate_key: str,
    runtime_ms: float,
) -> dict[str, Any]:
    extracted = list(bundle.decision_only_extracted_periods)
    predicted = list(predicted_periods) if predicted_periods is not None else None
    effective = predicted if decision == "RECONCILE" and predicted is not None else extracted
    record = _base_record(bundle.inference)
    record.update({
        "decision": decision,
        "decision_reason": reason,
        "extracted_period_keys": json_period_keys(extracted),
        "predicted_period_keys": json_period_keys(predicted) if predicted is not None else None,
        "effective_period_keys": json_period_keys(effective),
        "predicted_periods": predicted,
        "effective_periods": effective,
        "value_column_period_mappings": compact_mappings,
        "intermediate_ref": {
            "path": "data/output/rq1/rq1c/baselines/b2_table_intermediates.jsonl",
            "key": intermediate_key,
            "artifact_sha256": "SEE_B2_DEVELOPMENT_MANIFEST",
        },
        "runtime_ms": round(runtime_ms, 3),
    })
    return record


def _empty_intermediate(candidate: RestrictedCandidate, reason: str) -> dict[str, Any]:
    return {
        "intermediate_key": candidate.chunk_id,
        "chunk_id": candidate.chunk_id,
        "method": METHOD,
        "protocol": PROTOCOL,
        "source_file": candidate.source_file,
        "source_page": candidate.source_page,
        "status": "ABSTAIN",
        "failure_reason": reason,
        "raw_table_bounds": None,
        "reconstructed_columns": [],
        "header_bands": [],
        "header_cells": [],
        "header_paths": [],
        "value_column_mappings": [],
        "predicted_periods": None,
    }


def skip_non_table(bundle: CandidateBundle) -> tuple[dict[str, Any], dict[str, Any]]:
    candidate = bundle.inference
    intermediate = _empty_intermediate(candidate, "UNSUPPORTED_NON_TABLE_CHUNK")
    intermediate["status"] = "SKIP"
    return (
        _finish(
            bundle,
            decision="SKIP",
            reason="UNSUPPORTED_NON_TABLE_CHUNK",
            predicted_periods=None,
            compact_mappings=[],
            intermediate_key=candidate.chunk_id,
            runtime_ms=0.0,
        ),
        intermediate,
    )


def _numeric_data_word(word: OCRWord, minimum_digits: int) -> bool:
    text = word.text.strip()
    if not is_financial_value(text):
        return False
    if text in {"-", "–", "—"}:
        return True
    return len(re.findall(r"\d", text)) >= minimum_digits


def _cluster_right_edges(
    observations: list[tuple[int, OCRWord]], tolerance: float,
) -> list[dict[str, Any]]:
    clusters: list[dict[str, Any]] = []
    for row_index, word in sorted(observations, key=lambda item: (item[1].right, item[0])):
        eligible = [
            cluster for cluster in clusters
            if abs(float(cluster["right_alignment"]) - word.right) <= tolerance
            and row_index not in cluster["row_ids"]
        ]
        if eligible:
            cluster = min(eligible, key=lambda item: abs(float(item["right_alignment"]) - word.right))
        else:
            cluster = {"cells": [], "row_ids": set(), "right_alignment": float(word.right)}
            clusters.append(cluster)
        cluster["cells"].append((row_index, word))
        cluster["row_ids"].add(row_index)
        cluster["right_alignment"] = median(item.right for _, item in cluster["cells"])
    return clusters


def _deduplicate_row_words(words: list[OCRWord], tolerance: float) -> list[OCRWord]:
    """Collapse OCR duplicates at one row/column before cross-row clustering."""
    groups: list[list[OCRWord]] = []
    for word in sorted(words, key=lambda item: item.right):
        if groups and abs(median(item.right for item in groups[-1]) - word.right) <= tolerance:
            groups[-1].append(word)
        else:
            groups.append([word])
    return [
        max(
            group,
            key=lambda item: (
                len(re.findall(r"\d", item.text)),
                item.width,
                item.confidence,
            ),
        )
        for group in groups
    ]


def reconstruct_numeric_columns(
    lines: list[OCRLine],
    *,
    table_bbox: Mapping[str, Any],
    first_data_row_top: int | float,
    expected_count: int,
    page_width: int,
    config: Mapping[str, Any],
) -> dict[str, Any]:
    """Infer stable numeric columns from recurring cells on multiple data rows."""
    if expected_count <= 0:
        return {"status": "ABSTAIN", "reason": "NO_EXPECTED_NUMERIC_VALUES", "columns": [], "data_row_count": 0}
    left = float(table_bbox["left"])
    right = float(table_bbox["right"])
    bottom = float(table_bbox["bottom"])
    zone_start = left + (right - left) * float(config["numeric_zone_start_ratio"])
    minimum_digits = int(config["minimum_financial_digits"])
    row_words: list[tuple[int, list[OCRWord]]] = []
    cluster_tolerance = page_width * float(config["right_edge_cluster_tolerance_ratio"])
    for index, line in enumerate(lines):
        if line.top < float(first_data_row_top) or line.bottom > bottom + 1:
            continue
        words = [
            word for word in line.words
            if zone_start <= word.center_x <= right
            and _numeric_data_word(word, minimum_digits)
        ]
        if words:
            row_words.append((index, _deduplicate_row_words(words, cluster_tolerance)))
    eligible_rows = [(index, words) for index, words in row_words if len(words) >= expected_count]
    observations = [(index, word) for index, words in eligible_rows for word in words]
    if len(eligible_rows) < int(config["minimum_support_rows"]):
        return {
            "status": "ABSTAIN",
            "reason": "INSUFFICIENT_MULTI_ROW_COLUMN_EVIDENCE",
            "columns": [],
            "data_row_count": len(eligible_rows),
        }
    clusters = _cluster_right_edges(observations, cluster_tolerance)
    required_support = max(
        int(config["minimum_support_rows"]),
        math.ceil(len(eligible_rows) * float(config["minimum_support_ratio"])),
    )
    stable = [cluster for cluster in clusters if len(cluster["row_ids"]) >= required_support]
    stable.sort(key=lambda item: float(item["right_alignment"]))
    if len(stable) < expected_count:
        return {
            "status": "ABSTAIN",
            "reason": "UNSTABLE_NUMERIC_COLUMNS",
            "columns": [],
            "data_row_count": len(eligible_rows),
            "stable_cluster_count": len(stable),
            "required_column_count": expected_count,
        }
    selected = stable[-expected_count:]
    centers = [median(word.center_x for _, word in item["cells"]) for item in selected]
    minimum_gap = page_width * float(config["minimum_column_gap_ratio"])
    if any(second - first < minimum_gap for first, second in zip(centers, centers[1:])):
        return {
            "status": "ABSTAIN",
            "reason": "AMBIGUOUS_COLUMN_CLUSTERING",
            "columns": [],
            "data_row_count": len(eligible_rows),
        }
    if expected_count == 1:
        boundaries = [(max(left, centers[0] - page_width * 0.10), min(right, centers[0] + page_width * 0.10))]
    else:
        midpoints = [(centers[i] + centers[i + 1]) / 2 for i in range(expected_count - 1)]
        outer_left = max(left, centers[0] - (centers[1] - centers[0]) / 2)
        outer_right = min(right, centers[-1] + (centers[-1] - centers[-2]) / 2)
        edges = [outer_left, *midpoints, outer_right]
        boundaries = [(edges[i], edges[i + 1]) for i in range(expected_count)]
    columns: list[dict[str, Any]] = []
    for column_id, (cluster, center, bounds) in enumerate(zip(selected, centers, boundaries, strict=True)):
        cells = [
            {
                "row_index": row_index,
                "text": word.text,
                "bbox": _word_bbox(word),
            }
            for row_index, word in sorted(cluster["cells"], key=lambda item: (item[0], item[1].left))
        ]
        columns.append({
            "column_id": column_id,
            "left_to_right_order": column_id,
            "center_x": round(float(center), 3),
            "right_alignment_x": round(float(cluster["right_alignment"]), 3),
            "bounds": {"left": round(bounds[0], 3), "right": round(bounds[1], 3)},
            "support_row_count": len(cluster["row_ids"]),
            "support_ratio": round(len(cluster["row_ids"]) / len(eligible_rows), 6),
            "supporting_numeric_cells": cells,
        })
    return {
        "status": "PASS",
        "reason": "STABLE_MULTI_ROW_NUMERIC_COLUMNS",
        "columns": columns,
        "data_row_count": len(eligible_rows),
        "stable_cluster_count": len(stable),
        "required_support_rows": required_support,
    }


def _temporal_parent_cue(text: str) -> bool:
    folded = fold_text(text)
    return bool(
        re.search(r"\b(?:quy|q)\s*(?:iv|iii|ii|i|[1-4])\b", folded)
        or re.search(r"\b(?:3|6|9|ba|sau|chin)\s+thang\b", folded)
        or "luy ke" in folded
        or "ket thuc ngay" in folded
    )


def _explicit_point_scope(text: str) -> bool:
    folded = fold_text(text)
    return any(cue in folded for cue in ("tai ngay", "tai thoi diem", "so du tai ngay"))


def _line_to_raw(line: OCRLine, line_index: int) -> dict[str, Any]:
    return {
        "line_index": line_index,
        "text": line.text,
        "bbox": bbox_dict(line),
        "words": [word.to_dict() for word in line.words],
    }


def identify_header_bands(
    lines: list[OCRLine],
    *,
    anchor_index: int,
    first_data_row_top: int | float,
    page_width: int,
    config: Mapping[str, Any],
) -> tuple[list[dict[str, Any]], dict[str, Any] | None]:
    if not 0 <= anchor_index < len(lines):
        return [], None
    heights = [max(1, line.bottom - line.top) for line in lines]
    typical_height = median(heights) if heights else 1.0
    start = anchor_index
    for _ in range(int(config["maximum_parent_bands"])):
        if start <= 0:
            break
        previous = lines[start - 1]
        current = lines[start]
        gap = current.top - previous.bottom
        if gap < 0 or gap > typical_height * float(config["parent_gap_ratio"]):
            break
        if not _temporal_parent_cue(previous.text):
            break
        start -= 1
    selected = [
        _line_to_raw(line, index)
        for index, line in enumerate(lines)
        if start <= index and line.top < float(first_data_row_top)
    ]
    context_start = max(0, start - int(config["context_line_limit"]))
    scope = None
    for index in range(start - 1, context_start - 1, -1):
        if _explicit_point_scope(lines[index].text):
            scope = _line_to_raw(lines[index], index)
            scope["semantic"] = "POINT_IN_TIME"
            break
    return selected, scope


def _split_words_into_cells(
    words: list[OCRWord], page_width: int, config: Mapping[str, Any],
) -> list[list[OCRWord]]:
    if not words:
        return []
    ordered = sorted(words, key=lambda item: item.left)
    typical_height = median(max(1, word.height) for word in ordered)
    threshold = max(
        typical_height * float(config["cell_gap_height_ratio"]),
        page_width * float(config["cell_gap_page_ratio"]),
    )
    cells: list[list[OCRWord]] = [[ordered[0]]]
    for word in ordered[1:]:
        gap = word.left - cells[-1][-1].right
        if gap > threshold:
            cells.append([word])
        else:
            cells[-1].append(word)
    return cells


def _cell_from_words(words: list[OCRWord], band_index: int, cell_index: int) -> dict[str, Any]:
    text = " ".join(word.text for word in words)
    bbox = {
        "left": min(word.left for word in words),
        "top": min(word.top for word in words),
        "right": max(word.right for word in words),
        "bottom": max(word.bottom for word in words),
    }
    if _temporal_parent_cue(text):
        role = "TEMPORAL_PARENT"
    elif DATE_RE.search(text):
        role = "TEMPORAL_LEAF"
    else:
        role = "OTHER"
    return {
        "cell_id": f"b{band_index}_c{cell_index}",
        "band_index": band_index,
        "text": text,
        "bbox": bbox,
        "center_x": round((bbox["left"] + bbox["right"]) / 2, 3),
        "role": role,
        "span_column_ids": [],
        "span_basis": None,
        "words": [word.to_dict() for word in words],
    }


def _assign_leaf_spans(
    cells: list[dict[str, Any]], columns: list[dict[str, Any]], page_width: int,
    tolerance_ratio: float,
) -> None:
    assigned: set[int] = set()
    for cell in sorted(cells, key=lambda item: float(item["center_x"])):
        distances = sorted(
            (abs(float(cell["center_x"]) - float(column["center_x"])), int(column["column_id"]))
            for column in columns
            if int(column["column_id"]) not in assigned
        )
        if distances and distances[0][0] <= page_width * tolerance_ratio:
            column_id = distances[0][1]
            cell["span_column_ids"] = [column_id]
            cell["span_basis"] = "NEAREST_COLUMN_CENTER_WITHIN_TOLERANCE"
            assigned.add(column_id)


def _assign_parent_spans(
    cells: list[dict[str, Any]], columns: list[dict[str, Any]], page_width: int,
    expansion_ratio: float,
) -> None:
    if not cells:
        return
    ordered = sorted(cells, key=lambda item: float(item["center_x"]))
    if len(ordered) == 1:
        cell = ordered[0]
        left = float(cell["bbox"]["left"]) - page_width * expansion_ratio
        right = float(cell["bbox"]["right"]) + page_width * expansion_ratio
        cell["span_column_ids"] = [
            int(column["column_id"]) for column in columns
            if left <= float(column["center_x"]) <= right
        ]
        cell["span_basis"] = "SINGLE_CELL_TEXT_EXTENT_WITH_TOLERANCE"
        return
    centers = [float(cell["center_x"]) for cell in ordered]
    separators = [(centers[index] + centers[index + 1]) / 2 for index in range(len(centers) - 1)]
    for index, cell in enumerate(ordered):
        left = -math.inf if index == 0 else separators[index - 1]
        right = math.inf if index == len(ordered) - 1 else separators[index]
        cell["span_column_ids"] = [
            int(column["column_id"]) for column in columns
            if left <= float(column["center_x"]) < right
        ]
        cell["span_basis"] = "SIBLING_CELL_VORONOI_BOUNDARIES"


def reconstruct_header_cells(
    bands: list[dict[str, Any]],
    *,
    columns: list[dict[str, Any]],
    page_width: int,
    config: Mapping[str, Any],
) -> list[dict[str, Any]]:
    all_cells: list[dict[str, Any]] = []
    for band_index, band in enumerate(bands):
        words = [OCRWord.from_dict(value) for value in band.get("words", [])]
        cells = [
            _cell_from_words(group, band_index, cell_index)
            for cell_index, group in enumerate(_split_words_into_cells(words, page_width, config))
        ]
        parents = [cell for cell in cells if cell["role"] == "TEMPORAL_PARENT"]
        leaves = [cell for cell in cells if cell["role"] == "TEMPORAL_LEAF"]
        _assign_parent_spans(
            parents, columns, page_width, float(config["single_parent_expansion_ratio"]),
        )
        _assign_leaf_spans(
            leaves, columns, page_width, float(config["leaf_alignment_tolerance_ratio"]),
        )
        all_cells.extend(cells)
    return all_cells


def _b2_period(period: Mapping[str, Any], raw_text: str) -> dict[str, Any]:
    output = dict(period)
    output["raw_text"] = raw_text
    output["source"] = "B2_PDF_OCR_TABLE_STRUCTURE"
    return output


def build_header_paths(
    columns: list[dict[str, Any]],
    cells: list[dict[str, Any]],
    point_scope: Mapping[str, Any] | None,
) -> list[dict[str, Any]]:
    paths: list[dict[str, Any]] = []
    parent_bands = sorted({int(cell["band_index"]) for cell in cells if cell["role"] == "TEMPORAL_PARENT"})
    leaf_bands = sorted({int(cell["band_index"]) for cell in cells if cell["role"] == "TEMPORAL_LEAF"})
    for column in columns:
        column_id = int(column["column_id"])
        selected_parents: list[dict[str, Any]] = []
        failure: str | None = None
        for band in parent_bands:
            candidates = [
                cell for cell in cells
                if cell["role"] == "TEMPORAL_PARENT"
                and int(cell["band_index"]) == band
                and column_id in cell["span_column_ids"]
            ]
            if len(candidates) > 1:
                failure = "AMBIGUOUS_HEADER_PATH"
                break
            if len(candidates) == 1:
                selected_parents.append(candidates[0])
        leaf_candidates = [
            cell for cell in cells
            if cell["role"] == "TEMPORAL_LEAF" and column_id in cell["span_column_ids"]
        ]
        if len(leaf_candidates) > 1:
            failure = failure or "AMBIGUOUS_HEADER_PATH"
        leaf = leaf_candidates[0] if len(leaf_candidates) == 1 else None
        if leaf is None and leaf_bands:
            failure = failure or "MISSING_LEAF_HEADER"
        if parent_bands and not selected_parents:
            failure = failure or "INCOMPLETE_PARENT_HEADER_COVERAGE"
        path_cells = [
            {
                "cell_id": cell["cell_id"],
                "text": cell["text"],
                "bbox": cell["bbox"],
                "span_column_ids": cell["span_column_ids"],
                "role": cell["role"],
            }
            for cell in sorted(selected_parents, key=lambda item: int(item["band_index"]))
        ]
        if leaf is not None:
            path_cells.append({
                "cell_id": leaf["cell_id"],
                "text": leaf["text"],
                "bbox": leaf["bbox"],
                "span_column_ids": leaf["span_column_ids"],
                "role": leaf["role"],
            })
        if failure is not None:
            paths.append({
                "column_id": column_id,
                "status": "ABSTAIN",
                "reason": failure,
                "path_cells": path_cells,
                "point_scope": dict(point_scope) if point_scope is not None else None,
                "parse_text": None,
                "canonical_period": None,
            })
            continue
        if selected_parents:
            parse_text = " / ".join([cell["text"] for cell in selected_parents] + ([leaf["text"]] if leaf else []))
        elif point_scope is not None and leaf is not None:
            parse_text = f"Tại ngày {leaf['text']}"
        elif leaf is not None:
            parse_text = str(leaf["text"])
        elif selected_parents:
            parse_text = " / ".join(cell["text"] for cell in selected_parents)
        else:
            parse_text = ""
        recognition = recognize_temporal_text(parse_text)
        period = _b2_period(recognition.period, parse_text) if recognition.period is not None else None
        paths.append({
            "column_id": column_id,
            "status": "PASS" if period is not None else "ABSTAIN",
            "reason": "UNIQUE_HEADER_PATH_PERIOD" if period is not None else recognition.reason,
            "path_cells": path_cells,
            "point_scope": dict(point_scope) if point_scope is not None else None,
            "parse_text": parse_text,
            "canonical_period": period,
        })
    return paths


def map_values_to_columns(
    candidate: RestrictedCandidate,
    selected_row: Mapping[str, Any],
    columns: list[dict[str, Any]],
    header_paths: list[dict[str, Any]],
    *,
    page_width: int,
    alignment_tolerance_ratio: float,
) -> tuple[list[dict[str, Any]], str | None]:
    source_values = list(selected_row.get("source_values") or [])
    boxes = list(selected_row.get("source_value_bboxes") or [])
    if not (len(candidate.raw_values) == len(source_values) == len(boxes)):
        return [], "INCOMPLETE_SOURCE_VALUE_MAPPING"
    by_column = {int(path["column_id"]): path for path in header_paths}
    used: set[int] = set()
    mappings: list[dict[str, Any]] = []
    tolerance = page_width * alignment_tolerance_ratio
    for value_index, (candidate_value, source_value, box) in enumerate(zip(
        candidate.raw_values, source_values, boxes, strict=True,
    )):
        distances = sorted(
            (abs(_box_right(box) - float(column["right_alignment_x"])), int(column["column_id"]))
            for column in columns
            if int(column["column_id"]) not in used
        )
        if not distances or distances[0][0] > tolerance:
            return mappings, "VALUE_COLUMN_ALIGNMENT_FAILED"
        if len(distances) > 1 and abs(distances[1][0] - distances[0][0]) <= 1e-6:
            return mappings, "AMBIGUOUS_VALUE_COLUMN_ALIGNMENT"
        column_id = distances[0][1]
        used.add(column_id)
        path = by_column.get(column_id)
        if path is None or path["status"] != "PASS" or path["canonical_period"] is None:
            reason = str(path["reason"]) if path is not None else "MISSING_HEADER_PATH"
            mappings.append({
                "value_index": value_index,
                "candidate_raw_value": candidate_value,
                "source_value": source_value,
                "source_value_bbox": box,
                "column_id": column_id,
                "header_path": path,
                "canonical_period": None,
                "mapping_status": "ABSTAIN",
                "mapping_reason": reason,
            })
            return mappings, reason
        mappings.append({
            "value_index": value_index,
            "candidate_raw_value": candidate_value,
            "source_value": source_value,
            "source_value_bbox": box,
            "column_id": column_id,
            "header_path": path,
            "canonical_period": path["canonical_period"],
            "mapping_status": "PASS",
            "mapping_reason": "UNIQUE_VALUE_COLUMN_HEADER_PATH",
        })
    if len(used) != len(columns):
        return mappings, "INCOMPLETE_VALUE_COLUMN_COVERAGE"
    return mappings, None


def _compact_mappings(mappings: Iterable[Mapping[str, Any]]) -> list[dict[str, Any]]:
    output: list[dict[str, Any]] = []
    for item in mappings:
        path = item.get("header_path") if isinstance(item.get("header_path"), Mapping) else {}
        output.append({
            "value_index": item.get("value_index"),
            "source_value": item.get("source_value"),
            "column_id": item.get("column_id"),
            "header_path_text": [cell.get("text") for cell in path.get("path_cells", [])],
            "canonical_period": item.get("canonical_period"),
            "mapping_status": item.get("mapping_status"),
            "mapping_reason": item.get("mapping_reason"),
        })
    return output


def infer_b2_candidate(
    bundle: CandidateBundle,
    *,
    lines: list[OCRLine] | None,
    layout: Any | None,
    page_width: int | None,
    page_height: int | None,
    ocr_metadata: Mapping[str, Any] | None,
    base_config: Mapping[str, Any],
    b2_config: Mapping[str, Any],
) -> tuple[dict[str, Any], dict[str, Any]]:
    started = time.perf_counter()
    candidate = bundle.inference
    if candidate.chunk_type != "table_row":
        return skip_non_table(bundle)
    if not candidate.source_file or candidate.source_page is None:
        intermediate = _empty_intermediate(candidate, "MISSING_SOURCE_FILE_OR_PAGE")
        return _finish(
            bundle, decision="ABSTAIN", reason="MISSING_SOURCE_FILE_OR_PAGE",
            predicted_periods=None, compact_mappings=[], intermediate_key=candidate.chunk_id,
            runtime_ms=(time.perf_counter() - started) * 1000,
        ), intermediate
    if lines is None or layout is None or page_width is None:
        intermediate = _empty_intermediate(candidate, "PAGE_PROCESSING_ERROR")
        return _finish(
            bundle, decision="ABSTAIN", reason="PAGE_PROCESSING_ERROR",
            predicted_periods=None, compact_mappings=[], intermediate_key=candidate.chunk_id,
            runtime_ms=(time.perf_counter() - started) * 1000,
        ), intermediate

    e1 = locate_source_row(candidate, lines, layout, base_config["shared_e1"])
    intermediate = _empty_intermediate(candidate, "E1_NOT_EVALUATED")
    intermediate.update({
        "shared_e1": e1,
        "ocr": dict(ocr_metadata or {}),
        "page_width": page_width,
        "page_height": page_height,
    })
    if e1["status"] != "PASS":
        reason = str(e1.get("failure_reason") or "E1_FAILED")
        intermediate["failure_reason"] = reason
        return _finish(
            bundle, decision="ABSTAIN", reason=reason, predicted_periods=None,
            compact_mappings=[], intermediate_key=candidate.chunk_id,
            runtime_ms=(time.perf_counter() - started) * 1000,
        ), intermediate
    if not e1.get("table_region_valid"):
        intermediate["failure_reason"] = "E1_TABLE_REGION_INVALID"
        return _finish(
            bundle, decision="ABSTAIN", reason="E1_TABLE_REGION_INVALID", predicted_periods=None,
            compact_mappings=[], intermediate_key=candidate.chunk_id,
            runtime_ms=(time.perf_counter() - started) * 1000,
        ), intermediate

    region = e1.get("table_region") or {}
    table_bbox = region.get("bbox") or {}
    first_data_top = region.get("first_data_row_top")
    anchor_index = region.get("header_anchor_line_index")
    intermediate["raw_table_bounds"] = table_bbox
    if not table_bbox or not isinstance(first_data_top, (int, float)) or not isinstance(anchor_index, int):
        intermediate["failure_reason"] = "INCOMPLETE_SANITIZED_E1_GEOMETRY"
        return _finish(
            bundle, decision="ABSTAIN", reason="INCOMPLETE_SANITIZED_E1_GEOMETRY",
            predicted_periods=None, compact_mappings=[], intermediate_key=candidate.chunk_id,
            runtime_ms=(time.perf_counter() - started) * 1000,
        ), intermediate

    column_result = reconstruct_numeric_columns(
        lines,
        table_bbox=table_bbox,
        first_data_row_top=first_data_top,
        expected_count=len(candidate.raw_values),
        page_width=page_width,
        config=b2_config["numeric_columns"],
    )
    intermediate["column_reconstruction"] = column_result
    intermediate["reconstructed_columns"] = column_result.get("columns", [])
    if column_result["status"] != "PASS":
        reason = str(column_result["reason"])
        intermediate["failure_reason"] = reason
        return _finish(
            bundle, decision="ABSTAIN", reason=reason, predicted_periods=None,
            compact_mappings=[], intermediate_key=candidate.chunk_id,
            runtime_ms=(time.perf_counter() - started) * 1000,
        ), intermediate

    bands, point_scope = identify_header_bands(
        lines,
        anchor_index=anchor_index,
        first_data_row_top=first_data_top,
        page_width=page_width,
        config=b2_config["headers"],
    )
    cells = reconstruct_header_cells(
        bands,
        columns=column_result["columns"],
        page_width=page_width,
        config=b2_config["headers"],
    )
    paths = build_header_paths(column_result["columns"], cells, point_scope)
    intermediate["header_bands"] = bands
    intermediate["header_cells"] = cells
    intermediate["table_temporal_scope"] = point_scope
    intermediate["header_paths"] = paths

    selected = e1.get("selected") or {}
    mappings, mapping_failure = map_values_to_columns(
        candidate,
        selected,
        column_result["columns"],
        paths,
        page_width=page_width,
        alignment_tolerance_ratio=float(b2_config["numeric_columns"]["source_value_alignment_tolerance_ratio"]),
    )
    intermediate["value_column_mappings"] = mappings
    compact = _compact_mappings(mappings)
    if mapping_failure is not None or len(mappings) != len(candidate.raw_values):
        reason = mapping_failure or "INCOMPLETE_VALUE_PERIOD_MAPPING"
        intermediate["failure_reason"] = reason
        return _finish(
            bundle, decision="ABSTAIN", reason=reason, predicted_periods=None,
            compact_mappings=compact, intermediate_key=candidate.chunk_id,
            runtime_ms=(time.perf_counter() - started) * 1000,
        ), intermediate

    predicted = [dict(item["canonical_period"]) for item in mappings if item["canonical_period"] is not None]
    if len(predicted) != len(candidate.raw_values) or not canonical_period_keys(predicted):
        intermediate["failure_reason"] = "EMPTY_OR_INCOMPLETE_CANONICAL_PERIOD_SET"
        return _finish(
            bundle, decision="ABSTAIN", reason="EMPTY_OR_INCOMPLETE_CANONICAL_PERIOD_SET",
            predicted_periods=None, compact_mappings=compact, intermediate_key=candidate.chunk_id,
            runtime_ms=(time.perf_counter() - started) * 1000,
        ), intermediate

    predicted_keys = canonical_period_keys(predicted)
    extracted_keys = canonical_period_keys(bundle.decision_only_extracted_periods)
    decision = "KEEP_VERIFIED" if predicted_keys == extracted_keys else "RECONCILE"
    reason = (
        "SOURCE_PERIODS_AGREE_WITH_EXTRACTED"
        if decision == "KEEP_VERIFIED"
        else "SOURCE_PERIODS_DIFFER_FROM_EXTRACTED"
    )
    intermediate["status"] = "PASS"
    intermediate["failure_reason"] = None
    intermediate["predicted_periods"] = predicted
    intermediate["decision"] = decision
    intermediate["decision_reason"] = reason
    return _finish(
        bundle, decision=decision, reason=reason, predicted_periods=predicted,
        compact_mappings=compact, intermediate_key=candidate.chunk_id,
        runtime_ms=(time.perf_counter() - started) * 1000,
    ), intermediate

