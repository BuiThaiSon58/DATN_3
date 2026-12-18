"""Align localized source values with child and parent temporal headers."""

from __future__ import annotations

import re
from typing import Any

from src.geometry.parsing import period_parser as geometry_periods
from src.geometry.parsing.period_parser import PeriodHeader
from src.parsing.evidence_period_parser import evidence_period_from_label
from src.parsing.layout_parser import OCRLine
from src.utils.provenance_matching import period_key

from .source_row import fold


def quarter_number(value: str) -> int | None:
    match = re.search(r"\bquy\s*(i{1,3}|iv|[1-4])\b", fold(value))
    if not match:
        return None
    raw = match.group(1).upper()
    return {"I": 1, "II": 2, "III": 3, "IV": 4}.get(raw, int(raw) if raw.isdigit() else None)

def supplemental_parents(line: OCRLine) -> list[dict[str, Any]]:
    words = list(line.words)
    found: list[dict[str, Any]] = []
    for start in range(len(words)):
        for length in range(2, min(11, len(words) - start) + 1):
            subset = words[start:start + length]
            raw = " ".join(word.text for word in subset)
            folded = fold(raw)
            semantic: str | None = None
            quarter: int | None = None
            if re.fullmatch(r"quy\s*(?:i{1,3}|iv|[1-4])(?:\s+ket\s+thuc\s+ngay)?", folded):
                semantic, quarter = "QUARTER", quarter_number(raw)
            elif re.fullmatch(r"giai\s+doan\s+(?:6|sau)\s+thang\s+ket\s+thuc\s+ngay", folded):
                semantic = "HALF_YEAR"
            elif re.fullmatch(r"luy\s+ke\s+tu\s+dau\s+nam\s+den\s+cuoi\s+quy\s+nay", folded):
                semantic = "YTD_TO_QUARTER"
            if semantic:
                found.append({
                    "raw": raw,
                    "semantic": semantic,
                    "quarter": quarter,
                    "left": subset[0].left,
                    "top": min(word.top for word in subset),
                    "right": subset[-1].right,
                    "bottom": max(word.bottom for word in subset),
                })
    found.sort(key=lambda item: (-(item["right"] - item["left"]), item["left"]))
    selected: list[dict[str, Any]] = []
    for item in found:
        if any(not (item["right"] < kept["left"] or item["left"] > kept["right"]) for kept in selected):
            continue
        selected.append(item)
    return sorted(selected, key=lambda item: item["left"])

def all_parents(line: OCRLine, parser=geometry_periods) -> list[dict[str, Any]]:
    base = [{
        "raw": parent.raw,
        "semantic": parent.semantic,
        "quarter": parent.quarter,
        "left": parent.left,
        "top": parent.top,
        "right": parent.right,
        "bottom": parent.bottom,
    } for parent in parser.detect_temporal_parent_headers(line)]
    extra = supplemental_parents(line)
    merged = list(base)
    for item in extra:
        if not any(item["semantic"] == old["semantic"] and abs(item["left"] - old["left"]) < 20 for old in merged):
            merged.append(item)
    return sorted(merged, key=lambda item: item["left"])

def child_alignment(headers: list[PeriodHeader], value_centers: list[float], page_width: int) -> tuple[float, list[PeriodHeader]]:
    ordered = sorted(headers, key=lambda item: item.center_x)
    if len(ordered) != len(value_centers) or not ordered:
        return 0.0, ordered
    tolerance = max(1.0, page_width * 0.08)
    distances = [abs(header.center_x - center) for header, center in zip(ordered, value_centers, strict=True)]
    if any(distance > tolerance for distance in distances):
        return 0.0, ordered
    return sum(max(0.0, 1.0 - distance / tolerance) for distance in distances) / len(distances), ordered

def select_child_headers(
    lines: list[OCRLine], row_index: int, value_centers: list[float], page_width: int,
    table_region: dict[str, Any] | None,
    parser=geometry_periods,
) -> dict[str, Any] | None:
    candidates = []
    region_periods = (table_region or {}).get("period_candidates") or []
    if region_periods:
        reconstructed = []
        for item in region_periods:
            box = item.get("bbox") or {}
            reconstructed.append(PeriodHeader(
                raw=str(item.get("raw") or ""),
                normalized=str(item.get("normalized") or ""),
                x=float(item.get("center_x") or 0),
                period_type=str(item.get("period_type") or "POINT_IN_TIME"),
                left=box.get("left"), top=box.get("top"),
                right=box.get("right"), bottom=box.get("bottom"),
            ))
        alignment, ordered = child_alignment(reconstructed, value_centers, page_width)
        if alignment > 0:
            header_center_y = sum(
                ((header.top or 0) + (header.bottom or 0)) / 2 for header in ordered
            ) / len(ordered)
            line_index = min(range(row_index), key=lambda index: abs(lines[index].center_y - header_center_y))
            candidates.append({
                "line_index": line_index,
                "line_text": lines[line_index].text,
                "alignment_score": alignment,
                "selection_score": 1.0 + alignment,
                "headers": ordered,
                "source": "E1_TABLE_REGION_PERIOD_CANDIDATES",
            })
    start = max(0, row_index - 8)
    for index in range(start, row_index):
        headers = [header for header in parser.detect_period_headers(lines[index]) if header.period_type != "DOCUMENT_PERIOD"]
        alignment, ordered = child_alignment(headers, value_centers, page_width)
        if alignment <= 0:
            continue
        proximity = 1.0 - (row_index - index - 1) / max(1, row_index - start)
        score = 0.80 * alignment + 0.20 * proximity
        candidates.append({
            "line_index": index,
            "line_text": lines[index].text,
            "alignment_score": alignment,
            "selection_score": score,
            "headers": ordered,
            "source": "BOUNDED_UPWARD_LINE_SEARCH",
        })
    return max(candidates, key=lambda item: (item["selection_score"], item["line_index"])) if candidates else None

def assign_parents(parents: list[dict[str, Any]], headers: list[PeriodHeader], page_width: int) -> tuple[list[dict[str, Any] | None], bool]:
    if not parents:
        return [None for _ in headers], False
    ordered_parents = sorted(parents, key=lambda item: (item["left"] + item["right"]) / 2)
    centers = [(item["left"] + item["right"]) / 2 for item in ordered_parents]
    boundaries = [(left + right) / 2 for left, right in zip(centers, centers[1:])]
    assignments: list[dict[str, Any] | None] = []
    for header in headers:
        parent_index = sum(header.center_x > boundary for boundary in boundaries)
        assignments.append(ordered_parents[parent_index])
    group_sizes = {
        id(parent): sum(assigned is parent for assigned in assignments)
        for parent in ordered_parents
    }
    ambiguous = any(size < 2 for size in group_sizes.values())
    return assignments, ambiguous

def period_from_source(header: PeriodHeader, parent: dict[str, Any] | None, sibling_quarter: int | None, balance_point: bool) -> dict[str, Any] | None:
    child = header.normalized
    year_match = re.match(r"((?:19|20)\d{2})", child)
    if not year_match:
        return None
    year = int(year_match.group(1))
    if parent:
        semantic = parent["semantic"]
        quarter = parent.get("quarter") or sibling_quarter
        if semantic == "QUARTER" and quarter:
            return evidence_period_from_label(f"{year}-Q{quarter}", raw_text=header.raw, role="TABLE_PERIOD", source="PDF_TABLE_HEADER").to_dict()
        if semantic == "HALF_YEAR":
            return evidence_period_from_label(f"{year}-H1", raw_text=header.raw, role="TABLE_PERIOD", source="PDF_TABLE_HEADER").to_dict()
        if semantic == "YTD_TO_QUARTER" and quarter:
            if quarter == 2:
                label = f"{year}-H1"
            else:
                end_month = quarter * 3
                end_day = 31 if end_month in {3, 12} else 30
                label = f"{year}-01-01/{year}-{end_month:02d}-{end_day:02d}"
            return evidence_period_from_label(label, raw_text=header.raw, role="TABLE_PERIOD", source="PDF_TABLE_HEADER").to_dict()
    if balance_point:
        period = evidence_period_from_label(child, raw_text=header.raw, role="TABLE_PERIOD", source="PDF_TABLE_HEADER")
        return period.to_dict() if period.type == "POINT_IN_TIME" else None
    period = evidence_period_from_label(child, raw_text=header.raw, role="TABLE_PERIOD", source="PDF_TABLE_HEADER")
    return period.to_dict() if period.type == "RANGE" else None

def align_header_value_period(candidate: dict[str, Any], lines: list[OCRLine], page_width: int, e1: dict[str, Any], *, parser=geometry_periods) -> dict[str, Any]:
    if e1["status"] != "PASS" or not e1.get("selected"):
        return {"status": "FAIL", "failure_reason": "E1_NOT_SUCCESSFUL"}
    selected = e1["selected"]
    row_index = int(selected["line_index"])
    value_centers = [
        (float(item["left"]) + float(item["left"]) + float(item["width"])) / 2
        for item in selected["source_value_bboxes"]
    ]
    child = select_child_headers(lines, row_index, value_centers, page_width, e1.get("table_region"), parser=parser)
    if child is None:
        debug_rows = []
        for index in range(max(0, row_index - 8), row_index):
            headers = [header for header in parser.detect_period_headers(lines[index]) if header.period_type != "DOCUMENT_PERIOD"]
            debug_rows.append({
                "line_index": index,
                "line_text": lines[index].text,
                "detected_headers": [header.to_dict() for header in headers],
            })
        return {
            "status": "FAIL",
            "failure_reason": "CHILD_HEADERS_NOT_ALIGNED",
            "value_centers": value_centers,
            "header_search_debug": debug_rows,
        }

    parent_rows = []
    parents: list[dict[str, Any]] = []
    for index in range(max(0, child["line_index"] - 4), child["line_index"]):
        detected = all_parents(lines[index], parser=parser)
        if detected:
            parent_rows.append({"line_index": index, "line_text": lines[index].text, "parents": detected})
            parents.extend(detected)
    sibling_quarters = {parent.get("quarter") for parent in parents if parent.get("semantic") == "QUARTER" and parent.get("quarter")}
    sibling_quarter = next(iter(sibling_quarters)) if len(sibling_quarters) == 1 else None
    assignments, ambiguous = assign_parents(parents, child["headers"], page_width)
    context = candidate.get("context") or {}
    balance_point = context.get("statement_type") == "BALANCE_SHEET" or "can doi" in fold(context.get("table_title"))
    periods = [
        period_from_source(header, parent, sibling_quarter, balance_point)
        for header, parent in zip(child["headers"], assignments, strict=True)
    ]
    complete = all(period is not None for period in periods)
    if ambiguous:
        status, reason = "FAIL", "PARENT_ASSIGNMENT_AMBIGUOUS"
    elif not complete:
        status, reason = "FAIL", "TEMPORAL_HYPOTHESIS_INCOMPLETE"
    else:
        status, reason = "PASS", None
    return {
        "status": status,
        "failure_reason": reason,
        "row_line_index": row_index,
        "row_text": selected["line_text"],
        "child_header_line_index": child["line_index"],
        "child_header_line_text": child["line_text"],
        "child_header_source": child["source"],
        "child_alignment_score": round(child["alignment_score"], 6),
        "child_headers": [header.to_dict() for header in child["headers"]],
        "parent_search_rows": parent_rows,
        "parent_assignments": assignments,
        "balance_point_rule_used": balance_point,
        "column_periods": periods,
        "canonical_period_keys": sorted({period_key(period) for period in periods if period is not None}),
        "alignment_evidence": [
            {
                "value_index": index,
                "raw_value": selected["source_values"][index],
                "value_bbox": selected["source_value_bboxes"][index],
                "child_header": child["headers"][index].to_dict(),
                "parent_header": assignments[index],
                "period": periods[index],
            }
            for index in range(len(child["headers"]))
        ],
    }
