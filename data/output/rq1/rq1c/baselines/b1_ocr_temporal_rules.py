"""B1: OCR + temporal rules with value-level source mappings."""

from __future__ import annotations

import re
import time
from statistics import median
from typing import Any, Iterable, Mapping

from baseline_common import (
    CandidateBundle,
    RestrictedCandidate,
    canonical_period_keys,
    json_period_keys,
)
from shared_e1 import bbox_dict, locate_source_row
from temporal_rules import TemporalRecognition, fold_text, recognize_temporal_text
from src.parsing.layout_parser import OCRLine
from src.utils.provenance_matching import period_key


METHOD = "b1_ocr_temporal_rules"
PROTOCOL = "conditional_shared_E1_localization"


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
    source_evidence: Mapping[str, Any],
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
        "source_evidence": dict(source_evidence),
        "runtime_ms": round(runtime_ms, 3),
    })
    return record


def skip_non_table(bundle: CandidateBundle) -> dict[str, Any]:
    return _finish(
        bundle,
        decision="SKIP",
        reason="UNSUPPORTED_NON_TABLE_CHUNK",
        predicted_periods=None,
        source_evidence={
            "row_bbox": None,
            "table_bbox": None,
            "raw_headers": [],
            "value_column_links": [],
        },
        runtime_ms=0.0,
    )


def abstain_without_page(bundle: CandidateBundle, reason: str, detail: str | None = None) -> dict[str, Any]:
    evidence: dict[str, Any] = {
        "row_bbox": None,
        "table_bbox": None,
        "raw_headers": [],
        "value_column_links": [],
    }
    if detail:
        evidence["error"] = detail
    return _finish(
        bundle,
        decision="ABSTAIN",
        reason=reason,
        predicted_periods=None,
        source_evidence=evidence,
        runtime_ms=0.0,
    )


def _header_lines(
    lines: list[OCRLine], e1: Mapping[str, Any], gap_ratio: float,
) -> list[OCRLine]:
    region = e1.get("table_region") if isinstance(e1.get("table_region"), Mapping) else {}
    anchor_index = region.get("header_anchor_line_index")
    if not isinstance(anchor_index, int) or not 0 <= anchor_index < len(lines):
        return []
    heights = [max(1, line.bottom - line.top) for line in lines]
    typical_height = median(heights) if heights else 1.0
    start = anchor_index
    while start > 0:
        previous = lines[start - 1]
        current = lines[start]
        if current.top - previous.bottom > typical_height * gap_ratio:
            break
        start -= 1
    first_data_top = region.get("first_data_row_top")
    upper_bound = int(first_data_top) if isinstance(first_data_top, (int, float)) else lines[anchor_index].bottom + 1
    return [line for line in lines[start:] if line.top < upper_bound]


def _has_structural_temporal_cue(line: OCRLine) -> bool:
    folded = fold_text(line.text)
    return (
        "quy" in folded
        or "ket thuc ngay" in folded
        or "luy ke" in folded
        or bool(re.search(r"\b(?:3|6|9|ba|sau|chin)\s+thang\b", folded))
    )


def _structural_header_lines(
    lines: list[OCRLine], e1: Mapping[str, Any], gap_ratio: float,
) -> list[OCRLine]:
    """Keep leaf headers and immediately connected temporal parent rows only."""
    region = e1.get("table_region") if isinstance(e1.get("table_region"), Mapping) else {}
    anchor_index = region.get("header_anchor_line_index")
    if not isinstance(anchor_index, int) or not 0 <= anchor_index < len(lines):
        return []
    heights = [max(1, line.bottom - line.top) for line in lines]
    typical_height = median(heights) if heights else 1.0
    start = anchor_index
    while start > 0:
        previous = lines[start - 1]
        current = lines[start]
        if current.top - previous.bottom > typical_height * gap_ratio:
            break
        if not _has_structural_temporal_cue(previous):
            break
        start -= 1
    first_data_top = region.get("first_data_row_top")
    upper_bound = int(first_data_top) if isinstance(first_data_top, (int, float)) else lines[anchor_index].bottom + 1
    return [line for line in lines[start:] if line.top < upper_bound]


def _nearest_point_scope(context_lines: list[OCRLine]) -> dict[str, Any] | None:
    for line in reversed(context_lines):
        folded = fold_text(line.text)
        if any(cue in folded for cue in ("tai ngay", "tai thoi diem", "so du tai ngay")):
            return {"text": line.text, "bbox": bbox_dict(line), "semantic": "POINT_IN_TIME"}
    return None


def _column_bounds(value_boxes: list[Mapping[str, Any]], table_bbox: Mapping[str, Any], page_width: int) -> list[tuple[float, float]]:
    centers = []
    for box in value_boxes:
        left = float(box["left"])
        right = float(box["right"]) if box.get("right") is not None else left + float(box["width"])
        centers.append((left + right) / 2)
    if centers != sorted(centers) or len(set(centers)) != len(centers):
        return []
    left_edge = max(float(table_bbox.get("left", 0)), 0.0)
    right_edge = min(float(table_bbox.get("right", page_width)), float(page_width))
    if len(centers) == 1:
        half_width = max(20.0, page_width * 0.08)
        return [(max(left_edge, centers[0] - half_width), min(right_edge, centers[0] + half_width))]
    midpoints = [(centers[index] + centers[index + 1]) / 2 for index in range(len(centers) - 1)]
    first = max(left_edge, centers[0] - (centers[1] - centers[0]) / 2)
    last = min(right_edge, centers[-1] + (centers[-1] - centers[-2]) / 2)
    boundaries = [first, *midpoints, last]
    return [(boundaries[index], boundaries[index + 1]) for index in range(len(centers))]


def _column_fragments(header_lines: list[OCRLine], left: float, right: float) -> list[dict[str, Any]]:
    output: list[dict[str, Any]] = []
    for line in header_lines:
        words = [word for word in line.words if left <= word.center_x <= right]
        if not words:
            continue
        output.append({
            "text": " ".join(word.text for word in words),
            "bbox": {
                "left": min(word.left for word in words),
                "top": min(word.top for word in words),
                "right": max(word.right for word in words),
                "bottom": max(word.bottom for word in words),
            },
            "words": [word.to_dict() for word in words],
        })
    return output


def _resolve_fragments(fragments: list[dict[str, Any]]) -> tuple[dict[str, Any] | None, str, list[dict[str, Any]]]:
    attempts: list[dict[str, Any]] = []
    successful: dict[tuple[str, ...], dict[str, Any]] = {}
    texts = [str(item["text"]) for item in fragments if str(item.get("text") or "").strip()]
    candidates = texts + ([" / ".join(texts)] if len(texts) > 1 else [])
    for text in candidates:
        result: TemporalRecognition = recognize_temporal_text(text)
        attempts.append({
            "raw_text": text,
            "status": result.status,
            "reason": result.reason,
            "period": result.period,
        })
        if result.status == "PASS" and result.period is not None:
            key = period_key(result.period, reporting=False)
            if key is not None:
                successful[key] = result.period
    if len(successful) == 1:
        return next(iter(successful.values())), "UNIQUE_COLUMN_TEMPORAL_MAPPING", attempts
    if len(successful) > 1:
        return None, "AMBIGUOUS_TEMPORAL_HEADER_ASSIGNMENT", attempts
    reasons = [str(item["reason"]) for item in attempts]
    priority = (
        "END_DATE_WITHOUT_DURATION_SEMANTICS",
        "DATE_WITHOUT_POINT_OR_DURATION_CUE",
        "MULTIPLE_TEMPORAL_HYPOTHESES",
        "NO_TEMPORAL_EXPRESSION",
    )
    reason = next((item for item in priority if item in reasons), "MISSING_TEMPORAL_HEADER")
    return None, reason, attempts


def _resolve_with_point_scope(
    fragments: list[dict[str, Any]], point_scope: Mapping[str, Any] | None,
) -> tuple[dict[str, Any] | None, str, list[dict[str, Any]]]:
    period, reason, attempts = _resolve_fragments(fragments)
    if period is not None or point_scope is None:
        return period, reason, attempts
    point_candidates: dict[tuple[str, ...], dict[str, Any]] = {}
    for fragment in fragments:
        raw = str(fragment.get("text") or "").strip()
        if not raw:
            continue
        result = recognize_temporal_text(f"Tại ngày {raw}")
        attempts.append({
            "raw_text": raw,
            "inherited_source_scope": dict(point_scope),
            "status": result.status,
            "reason": result.reason,
            "period": result.period,
        })
        if result.status == "PASS" and result.period is not None:
            key = period_key(result.period, reporting=False)
            if key is not None:
                point_candidates[key] = result.period
    if len(point_candidates) == 1:
        return next(iter(point_candidates.values())), "SOURCE_POINT_SCOPE_PLUS_COLUMN_DATE", attempts
    if len(point_candidates) > 1:
        return None, "AMBIGUOUS_TEMPORAL_HEADER_ASSIGNMENT", attempts
    return None, reason, attempts


def value_mapping_failure(
    expected_count: int,
    source_values: list[str],
    value_boxes: list[Mapping[str, Any]],
    component_scores: list[float],
    window_scores: list[float],
    b1_config: Mapping[str, Any],
) -> str | None:
    """Validate completeness and uniqueness before temporal header assignment."""
    if not (
        len(source_values) == len(value_boxes) == expected_count
        and len(component_scores) == expected_count
    ):
        return "INCOMPLETE_VALUE_COLUMN_MAPPING"
    if any(score < float(b1_config["minimum_value_similarity"]) for score in component_scores):
        return "LOW_CONFIDENCE_VALUE_MATCH"
    if (
        len(window_scores) > 1
        and window_scores[0] - window_scores[1]
        <= float(b1_config["value_window_ambiguity_margin"])
    ):
        return "AMBIGUOUS_VALUE_COLUMN_MAPPING"
    return None


def infer_b1_candidate(
    bundle: CandidateBundle,
    *,
    lines: list[OCRLine] | None,
    layout: Any | None,
    page_width: int | None,
    page_height: int | None,
    ocr_metadata: Mapping[str, Any] | None,
    config: Mapping[str, Any],
) -> dict[str, Any]:
    started = time.perf_counter()
    candidate = bundle.inference
    if candidate.chunk_type != "table_row":
        return skip_non_table(bundle)
    if not candidate.source_file or candidate.source_page is None:
        return abstain_without_page(bundle, "MISSING_SOURCE_FILE_OR_PAGE")
    if lines is None or layout is None or page_width is None:
        return abstain_without_page(bundle, "PAGE_PROCESSING_ERROR")

    e1 = locate_source_row(candidate, lines, layout, config["shared_e1"])
    base_evidence: dict[str, Any] = {
        "row_bbox": (e1.get("selected") or {}).get("source_row_bbox"),
        "table_bbox": (e1.get("table_region") or {}).get("bbox"),
        "raw_headers": [],
        "value_column_links": [],
        "shared_e1": e1,
        "ocr": dict(ocr_metadata or {}),
        "page_width": page_width,
        "page_height": page_height,
    }
    if e1["status"] != "PASS":
        return _finish(
            bundle, decision="ABSTAIN", reason=str(e1.get("failure_reason") or "E1_FAILED"),
            predicted_periods=None, source_evidence=base_evidence,
            runtime_ms=(time.perf_counter() - started) * 1000,
        )
    if not e1.get("table_region_valid"):
        return _finish(
            bundle, decision="ABSTAIN", reason="E1_TABLE_REGION_INVALID",
            predicted_periods=None, source_evidence=base_evidence,
            runtime_ms=(time.perf_counter() - started) * 1000,
        )

    selected = e1.get("selected") or {}
    source_values = list(selected.get("source_values") or [])
    value_boxes = list(selected.get("source_value_bboxes") or [])
    component_scores = list(selected.get("value_component_scores") or [])
    window_scores = list(e1.get("value_window_scores") or [])
    mapping_failure = value_mapping_failure(
        len(candidate.raw_values), source_values, value_boxes,
        component_scores, window_scores, config["b1"],
    )
    if mapping_failure is not None:
        return _finish(
            bundle, decision="ABSTAIN", reason=mapping_failure,
            predicted_periods=None, source_evidence=base_evidence,
            runtime_ms=(time.perf_counter() - started) * 1000,
        )

    table_bbox = (e1.get("table_region") or {}).get("bbox") or {}
    bounds = _column_bounds(value_boxes, table_bbox, page_width)
    if len(bounds) != len(candidate.raw_values):
        return _finish(
            bundle, decision="ABSTAIN", reason="AMBIGUOUS_NUMERIC_COLUMNS",
            predicted_periods=None, source_evidence=base_evidence,
            runtime_ms=(time.perf_counter() - started) * 1000,
        )
    context_headers = _header_lines(lines, e1, float(config["b1"]["header_gap_ratio"]))
    headers = _structural_header_lines(lines, e1, float(config["b1"]["header_gap_ratio"]))
    point_scope = _nearest_point_scope(context_headers)
    base_evidence["raw_headers"] = [
        {"text": line.text, "bbox": bbox_dict(line), "words": [word.to_dict() for word in line.words]}
        for line in headers
    ]
    base_evidence["header_context_lines"] = [
        {"text": line.text, "bbox": bbox_dict(line)} for line in context_headers
    ]
    base_evidence["table_temporal_scope"] = point_scope
    if not headers:
        return _finish(
            bundle, decision="ABSTAIN", reason="MISSING_TEMPORAL_HEADER",
            predicted_periods=None, source_evidence=base_evidence,
            runtime_ms=(time.perf_counter() - started) * 1000,
        )

    links: list[dict[str, Any]] = []
    predicted: list[dict[str, Any]] = []
    failure_reason: str | None = None
    for index, (candidate_value, source_value, box, column_bounds) in enumerate(zip(
        candidate.raw_values, source_values, value_boxes, bounds, strict=True,
    )):
        fragments = _column_fragments(headers, *column_bounds)
        period, mapping_reason, attempts = _resolve_with_point_scope(fragments, point_scope)
        link = {
            "value_index": index,
            "candidate_raw_value": candidate_value,
            "source_value": source_value,
            "source_value_bbox": box,
            "numeric_column": index,
            "numeric_column_bounds": {"left": column_bounds[0], "right": column_bounds[1]},
            "raw_temporal_headers": fragments,
            "inherited_table_temporal_scope": point_scope,
            "temporal_parse_attempts": attempts,
            "canonical_period": period,
            "mapping_status": "PASS" if period is not None else "ABSTAIN",
            "mapping_reason": mapping_reason,
        }
        links.append(link)
        if period is None:
            failure_reason = failure_reason or mapping_reason
        else:
            predicted.append(period)
    base_evidence["value_column_links"] = links
    if failure_reason is not None or len(predicted) != len(candidate.raw_values):
        return _finish(
            bundle, decision="ABSTAIN", reason=failure_reason or "INCOMPLETE_VALUE_PERIOD_MAPPING",
            predicted_periods=None, source_evidence=base_evidence,
            runtime_ms=(time.perf_counter() - started) * 1000,
        )

    predicted_keys = canonical_period_keys(predicted)
    extracted_keys = canonical_period_keys(bundle.decision_only_extracted_periods)
    if not predicted_keys:
        return _finish(
            bundle, decision="ABSTAIN", reason="EMPTY_CANONICAL_PERIOD_SET",
            predicted_periods=None, source_evidence=base_evidence,
            runtime_ms=(time.perf_counter() - started) * 1000,
        )
    decision = "KEEP_VERIFIED" if predicted_keys == extracted_keys else "RECONCILE"
    reason = (
        "SOURCE_PERIODS_AGREE_WITH_EXTRACTED"
        if decision == "KEEP_VERIFIED"
        else "SOURCE_PERIODS_DIFFER_FROM_EXTRACTED"
    )
    return _finish(
        bundle, decision=decision, reason=reason,
        predicted_periods=predicted, source_evidence=base_evidence,
        runtime_ms=(time.perf_counter() - started) * 1000,
    )

