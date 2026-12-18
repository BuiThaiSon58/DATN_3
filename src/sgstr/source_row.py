"""Locate a financial table row and align its numeric values to source words."""

from __future__ import annotations

import math
import re
import unicodedata
from difflib import SequenceMatcher
from typing import Any

from src.parsing.layout_parser import OCRLine
from src.parsing.table_region_detector import _numeric_words


def fold(value: str | None) -> str:
    text = unicodedata.normalize("NFD", (value or "").casefold().replace("đ", "d"))
    text = "".join(char for char in text if unicodedata.category(char) != "Mn")
    return re.sub(r"[^a-z0-9]+", " ", text).strip()

def text_similarity(left: str | None, right: str | None) -> float:
    a, b = fold(left), fold(right)
    if not a or not b:
        return 0.0
    return SequenceMatcher(None, a, b).ratio()

def numeric_signature(value: str | None) -> str:
    raw = (value or "").strip()
    negative = raw.startswith("(") and raw.endswith(")") or raw.startswith("-")
    digits = "".join(re.findall(r"\d", raw))
    return ("-" if negative else "") + digits

def numeric_similarity(left: str, right: str) -> float:
    a, b = numeric_signature(left), numeric_signature(right)
    if not a or not b:
        return 0.0
    return SequenceMatcher(None, a, b).ratio()

def bbox_dict(line: OCRLine) -> dict[str, int]:
    return {"left": line.left, "top": line.top, "right": line.right, "bottom": line.bottom}

def vertical_bbox_score(left: dict[str, Any] | None, right: dict[str, Any] | None) -> float:
    if not left or not right:
        return 0.0
    intersection = max(0.0, min(float(left["bottom"]), float(right["bottom"])) - max(float(left["top"]), float(right["top"])))
    minimum_height = max(1.0, min(float(left["bottom"]) - float(left["top"]), float(right["bottom"]) - float(right["top"])))
    overlap = intersection / minimum_height
    left_center = (float(left["top"]) + float(left["bottom"])) / 2
    right_center = (float(right["top"]) + float(right["bottom"])) / 2
    scale = max(1.0, minimum_height * 2)
    proximity = math.exp(-abs(left_center - right_center) / scale)
    return min(1.0, 0.7 * overlap + 0.3 * proximity)

def best_value_window(candidate_values: list[str], numeric_words: list[Any]) -> tuple[list[Any], float]:
    expected = len(candidate_values)
    if expected == 0 or len(numeric_words) < expected:
        return [], 0.0
    best_words: list[Any] = []
    best_score = -1.0
    for start in range(len(numeric_words) - expected + 1):
        selected = numeric_words[start:start + expected]
        score = sum(
            numeric_similarity(candidate, word.text)
            for candidate, word in zip(candidate_values, selected, strict=True)
        ) / expected
        if score > best_score:
            best_words, best_score = selected, score
    return best_words, max(0.0, best_score)

def source_label(line: OCRLine, selected_values: list[Any]) -> str:
    if not selected_values:
        return line.text
    first_value = min(word.left for word in selected_values)
    return " ".join(word.text for word in line.words if word.right < first_value).strip(" |:-")

def region_for_line(layout: Any, line: OCRLine) -> Any | None:
    candidates = []
    target = bbox_dict(line)
    for region in layout.regions:
        row_scores = [vertical_bbox_score(target, bbox_dict(candidate.line)) for candidate in region.data_candidates]
        score = max(row_scores, default=0.0)
        if score >= 0.60:
            candidates.append((score, region))
    return max(candidates, key=lambda item: item[0])[1] if candidates else None

def locate_source_row(candidate: dict[str, Any], lines: list[OCRLine], layout: Any) -> dict[str, Any]:
    context = candidate.get("context") or {}
    candidate_values = [str(value.get("raw_value") or "") for value in context.get("values") or []]
    candidate_bbox = (candidate.get("source_location") or {}).get("bbox") or context.get("source_bbox")
    scored: list[dict[str, Any]] = []
    for index, line in enumerate(lines):
        numeric = sorted(_numeric_words(line), key=lambda word: word.left)
        selected, value_score = best_value_window(candidate_values, numeric)
        if not selected:
            continue
        label = source_label(line, selected)
        line_bbox = bbox_dict(line)
        bbox_score = vertical_bbox_score(candidate_bbox, line_bbox)
        label_score = text_similarity(context.get("row_label"), label)
        title_score = text_similarity(context.get("table_title"), layout.table_title)
        total = 0.25 * bbox_score + 0.30 * label_score + 0.40 * value_score + 0.05 * title_score
        scored.append({
            "line_index": index,
            "line_text": line.text,
            "source_row_label": label,
            "source_values": [word.text for word in selected],
            "source_value_bboxes": [word.to_dict() for word in selected],
            "source_row_bbox": line_bbox,
            "bbox_score": round(bbox_score, 6),
            "label_score": round(label_score, 6),
            "value_score": round(value_score, 6),
            "table_title_score": round(title_score, 6),
            "total_score": round(total, 6),
        })
    scored.sort(key=lambda row: (-row["total_score"], row["line_index"]))
    best = scored[0] if scored else None
    second_score = scored[1]["total_score"] if len(scored) > 1 else None
    accepted = bool(
        best
        and best["total_score"] >= 0.80
        and best["value_score"] >= 0.75
        and (best["label_score"] >= 0.70 or best["bbox_score"] >= 0.60)
        and (second_score is None or best["total_score"] - second_score >= 0.10)
    )
    region = region_for_line(layout, lines[best["line_index"]]) if accepted and best else None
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
        "top_candidates": scored[:5],
        "table_region": region.to_dict() if region is not None else None,
        "table_region_valid": bool(region and region.is_valid),
    }
