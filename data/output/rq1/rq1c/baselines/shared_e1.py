"""Clean-room shared E1 adapter for conditional RQ1c baseline comparison.

The scoring protocol mirrors the locked E1 localization implementation, but this
module exposes no temporal header predictions, E2 output, or safety decisions.
"""

from __future__ import annotations

import math
import re
import unicodedata
from difflib import SequenceMatcher
from typing import Any, Mapping

from baseline_common import RestrictedCandidate
from src.parsing.layout_parser import OCRLine
from src.parsing.table_region_detector import _numeric_words


def fold(value: str | None) -> str:
    text = unicodedata.normalize("NFD", (value or "").casefold().replace("đ", "d"))
    text = "".join(char for char in text if unicodedata.category(char) != "Mn")
    return re.sub(r"[^a-z0-9]+", " ", text).strip()


def text_similarity(left: str | None, right: str | None) -> float:
    first, second = fold(left), fold(right)
    if not first or not second:
        return 0.0
    return SequenceMatcher(None, first, second).ratio()


def numeric_signature(value: str | None) -> str:
    raw = (value or "").strip()
    negative = (raw.startswith("(") and raw.endswith(")")) or raw.startswith("-")
    digits = "".join(re.findall(r"\d", raw))
    return ("-" if negative else "") + digits


def numeric_similarity(left: str, right: str) -> float:
    first, second = numeric_signature(left), numeric_signature(right)
    if not first or not second:
        return 0.0
    return SequenceMatcher(None, first, second).ratio()


def bbox_dict(line: OCRLine) -> dict[str, int]:
    return {"left": line.left, "top": line.top, "right": line.right, "bottom": line.bottom}


def vertical_bbox_score(left: Mapping[str, Any] | None, right: Mapping[str, Any] | None) -> float:
    if not left or not right:
        return 0.0
    intersection = max(
        0.0,
        min(float(left["bottom"]), float(right["bottom"]))
        - max(float(left["top"]), float(right["top"])),
    )
    minimum_height = max(
        1.0,
        min(
            float(left["bottom"]) - float(left["top"]),
            float(right["bottom"]) - float(right["top"]),
        ),
    )
    overlap = intersection / minimum_height
    left_center = (float(left["top"]) + float(left["bottom"])) / 2
    right_center = (float(right["top"]) + float(right["bottom"])) / 2
    proximity = math.exp(-abs(left_center - right_center) / max(1.0, minimum_height * 2))
    return min(1.0, 0.7 * overlap + 0.3 * proximity)


def value_windows(candidate_values: list[str], numeric_words: list[Any]) -> list[dict[str, Any]]:
    expected = len(candidate_values)
    if expected == 0 or len(numeric_words) < expected:
        return []
    windows: list[dict[str, Any]] = []
    for start in range(len(numeric_words) - expected + 1):
        selected = numeric_words[start:start + expected]
        component_scores = [
            numeric_similarity(candidate, word.text)
            for candidate, word in zip(candidate_values, selected, strict=True)
        ]
        windows.append({
            "start": start,
            "words": selected,
            "component_scores": component_scores,
            "score": sum(component_scores) / expected,
        })
    return sorted(windows, key=lambda item: (-item["score"], item["start"]))


def source_label(line: OCRLine, selected_values: list[Any]) -> str:
    if not selected_values:
        return line.text
    first_value = min(word.left for word in selected_values)
    return " ".join(word.text for word in line.words if word.right < first_value).strip(" |:-")


def region_for_line(layout: Any, line: OCRLine, minimum_overlap: float) -> Any | None:
    candidates = []
    target = bbox_dict(line)
    for region in layout.regions:
        row_scores = [
            vertical_bbox_score(target, bbox_dict(candidate.line))
            for candidate in region.data_candidates
        ]
        score = max(row_scores, default=0.0)
        if score >= minimum_overlap:
            candidates.append((score, region))
    return max(candidates, key=lambda item: item[0])[1] if candidates else None


def _line_index(lines: list[OCRLine], target: OCRLine) -> int | None:
    for index, line in enumerate(lines):
        if line is target:
            return index
    for index, line in enumerate(lines):
        if bbox_dict(line) == bbox_dict(target) and line.text == target.text:
            return index
    return None


def _raw_line(line: OCRLine, index: int | None = None) -> dict[str, Any]:
    value: dict[str, Any] = {
        "text": line.text,
        "bbox": bbox_dict(line),
        "words": [word.to_dict() for word in line.words],
    }
    if index is not None:
        value["line_index"] = index
    return value


def sanitized_region(region: Any, lines: list[OCRLine]) -> dict[str, Any]:
    region_indexes = [_line_index(lines, line) for line in region.lines]
    data_indexes = [_line_index(lines, candidate.line) for candidate in region.data_candidates]
    first_data = min((candidate.line.top for candidate in region.data_candidates), default=None)
    header_line = region.lines[0] if region.lines else None
    return {
        "bbox": region.bbox.to_dict(),
        "is_valid": bool(region.is_valid),
        "structured_row_count": int(region.structured_row_count),
        "geometry_confidence": float(region.geometry_confidence),
        "structure_confidence": float(region.structure_confidence),
        "table_quality_score": float(region.table_quality_score),
        "numeric_column_centers": [float(value) for value in region.column_centers],
        "header_anchor_bbox": bbox_dict(header_line) if header_line is not None else None,
        "header_anchor_line_index": _line_index(lines, header_line) if header_line is not None else None,
        "first_data_row_top": first_data,
        "region_line_indexes": region_indexes,
        "data_line_indexes": data_indexes,
        "raw_region_lines": [
            _raw_line(line, index)
            for line, index in zip(region.lines, region_indexes, strict=True)
        ],
        "sanitized_temporal_fields_removed": True,
    }


def locate_source_row(
    candidate: RestrictedCandidate,
    lines: list[OCRLine],
    layout: Any,
    e1_config: Mapping[str, Any],
) -> dict[str, Any]:
    candidate_values = list(candidate.raw_values)
    scored: list[dict[str, Any]] = []
    internal: list[tuple[dict[str, Any], list[Any], list[dict[str, Any]]]] = []
    for index, line in enumerate(lines):
        numeric = sorted(_numeric_words(line), key=lambda word: word.left)
        windows = value_windows(candidate_values, numeric)
        if not windows:
            continue
        best_window = windows[0]
        selected = list(best_window["words"])
        label = source_label(line, selected)
        line_bbox = bbox_dict(line)
        bbox_score = vertical_bbox_score(candidate.source_bbox, line_bbox)
        label_score = text_similarity(candidate.row_label, label)
        title_score = text_similarity(candidate.table_title, layout.table_title)
        value_score = float(best_window["score"])
        total = (
            float(e1_config["bbox_weight"]) * bbox_score
            + float(e1_config["label_weight"]) * label_score
            + float(e1_config["value_weight"]) * value_score
            + float(e1_config["title_weight"]) * title_score
        )
        public = {
            "line_index": index,
            "line_text": line.text,
            "source_row_label": label,
            "source_values": [word.text for word in selected],
            "source_value_bboxes": [word.to_dict() for word in selected],
            "source_row_bbox": line_bbox,
            "value_component_scores": [round(float(x), 6) for x in best_window["component_scores"]],
            "value_window_score": round(value_score, 6),
            "value_window_runner_up_score": round(float(windows[1]["score"]), 6) if len(windows) > 1 else None,
            "bbox_score": round(bbox_score, 6),
            "label_score": round(label_score, 6),
            "value_score": round(value_score, 6),
            "table_title_score": round(title_score, 6),
            "total_score": round(total, 6),
        }
        scored.append(public)
        internal.append((public, selected, windows))
    ranked = sorted(internal, key=lambda item: (-item[0]["total_score"], item[0]["line_index"]))
    best_item = ranked[0] if ranked else None
    best = best_item[0] if best_item else None
    second_score = ranked[1][0]["total_score"] if len(ranked) > 1 else None
    accepted = bool(
        best
        and best["total_score"] >= float(e1_config["minimum_total_score"])
        and best["value_score"] >= float(e1_config["minimum_value_score"])
        and (
            best["label_score"] >= float(e1_config["minimum_label_score"])
            or best["bbox_score"] >= float(e1_config["minimum_bbox_score"])
        )
        and (
            second_score is None
            or best["total_score"] - second_score >= float(e1_config["minimum_runner_up_margin"])
        )
    )
    region = None
    if accepted and best is not None:
        region = region_for_line(
            layout,
            lines[best["line_index"]],
            float(e1_config["region_row_overlap"]),
        )
    best_windows = best_item[2] if best_item else []
    return {
        "status": "PASS" if accepted and region is not None else "FAIL",
        "row_localized": accepted,
        "table_region_localized": region is not None,
        "failure_reason": (
            None if accepted and region is not None
            else "NO_UNIQUE_ROW_MATCH" if not accepted
            else "TABLE_REGION_NOT_LOCALIZED"
        ),
        "selected": best if accepted else None,
        "second_best_score": second_score,
        "top_candidates": [item[0] for item in ranked[:5]],
        "table_region": sanitized_region(region, lines) if region is not None else None,
        "table_region_valid": bool(region and region.is_valid),
        "value_window_scores": [round(float(item["score"]), 6) for item in best_windows[:5]],
        "conditional_shared_e1": True,
        "temporal_predictions_exposed": False,
    }

