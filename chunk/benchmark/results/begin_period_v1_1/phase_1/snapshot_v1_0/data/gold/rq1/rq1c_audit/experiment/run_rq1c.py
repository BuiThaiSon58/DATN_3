#!/usr/bin/env python3
"""Unified SG-STR runner for RQ1c.

The final ``infer`` phase runs E1/E2 and mandatory C8/C7 safety gates over
every frozen candidate without reading query or Gold data. The ``evaluate``
phase verifies inference hashes before opening Gold provenance.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import re
import subprocess
import time
import unicodedata
from collections import Counter, defaultdict
from copy import deepcopy
from dataclasses import asdict
from difflib import SequenceMatcher
from pathlib import Path
from typing import Any, Iterable


OUT = Path(__file__).resolve().parent


def find_root(start: Path) -> Path:
    for path in (start, *start.parents):
        if (path / "config.py").is_file() and (path / "src").is_dir():
            return path
    raise RuntimeError("Repository root not found")


ROOT = find_root(OUT)

import sys

if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import config as repo_config
from src.parsing.evidence_period_parser import evidence_period_from_label
from src.parsing.layout_parser import OCRLine, group_words_into_lines
from src.parsing.ocr import ocr_page
from src.parsing.period_parser import (
    PeriodHeader,
    detect_period_headers,
    detect_temporal_parent_headers,
)
from src.parsing.table_layout_parser import detect_financial_table
from src.parsing.table_region_detector import _numeric_words
from src.schemas.models import PipelineConfig
from src.utils.provenance_matching import period_key


POOL = ROOT / "data/output/rq1/shared/v2/query_candidates_v2.jsonl"
LOCK = ROOT / "data/output/rq1/shared/v2/query_candidates_v2.lock.json"
PDF_DIR = ROOT / "data/pdf"
S5_REFERENCE = OUT.parent / "S5_pdf_verification.csv"

E1_OUTPUT = OUT / "E1_source_localization.jsonl"
E2_OUTPUT = OUT / "E2_header_value_period_alignment.jsonl"
MANIFEST_OUTPUT = OUT / "E1_E2_run_manifest.json"
EVALUATION_OUTPUT = OUT / "E1_E2_posthoc_evaluation.csv"
SUMMARY_OUTPUT = OUT / "E1_E2_summary.json"

DEV_CASES = {
    "A": "FPT_Baocaotaichinh_Q2_2026_Congtyme_p0006_table_005",
    "B": "VNM_Baocaotaichinh_Q2_2025_Soatxet_Hopnhat_p0010_table_008",
    "C": "FPT_Baocaotaichinh_Q2_2026_Congtyme_p0004_table_011",
    "D": "VNM_Baocaotaichinh_Q2_2025_Soatxet_Hopnhat_p0014_table_001",
}

S5_BY_CASE = {"A": "S5-04", "B": "S5-06", "C": "S5-10", "D": "S5-08"}


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    with path.open("r", encoding="utf-8") as stream:
        return [json.loads(line) for line in stream if line.strip()]


def write_json(path: Path, value: Any) -> None:
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def write_jsonl(path: Path, rows: Iterable[dict[str, Any]]) -> None:
    path.write_text(
        "".join(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n" for row in rows),
        encoding="utf-8",
    )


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


def all_parents(line: OCRLine) -> list[dict[str, Any]]:
    base = [{
        "raw": parent.raw,
        "semantic": parent.semantic,
        "quarter": parent.quarter,
        "left": parent.left,
        "top": parent.top,
        "right": parent.right,
        "bottom": parent.bottom,
    } for parent in detect_temporal_parent_headers(line)]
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
        headers = [header for header in detect_period_headers(lines[index]) if header.period_type != "DOCUMENT_PERIOD"]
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


def align_header_value_period(candidate: dict[str, Any], lines: list[OCRLine], page_width: int, e1: dict[str, Any]) -> dict[str, Any]:
    if e1["status"] != "PASS" or not e1.get("selected"):
        return {"status": "FAIL", "failure_reason": "E1_NOT_SUCCESSFUL"}
    selected = e1["selected"]
    row_index = int(selected["line_index"])
    value_centers = [
        (float(item["left"]) + float(item["left"]) + float(item["width"])) / 2
        for item in selected["source_value_bboxes"]
    ]
    child = select_child_headers(lines, row_index, value_centers, page_width, e1.get("table_region"))
    if child is None:
        debug_rows = []
        for index in range(max(0, row_index - 8), row_index):
            headers = [header for header in detect_period_headers(lines[index]) if header.period_type != "DOCUMENT_PERIOD"]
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
        detected = all_parents(lines[index])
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


def load_candidates() -> dict[str, dict[str, Any]]:
    wanted = set(DEV_CASES.values())
    found: dict[str, dict[str, Any]] = {}
    for row in read_jsonl(POOL):
        # Query-level data is deliberately discarded. Only candidate records enter inference.
        for candidate in row.get("candidates") or []:
            chunk_id = str(candidate.get("chunk_id"))
            if chunk_id in wanted and chunk_id not in found:
                found[chunk_id] = candidate
    missing = wanted - set(found)
    if missing:
        raise RuntimeError(f"Missing development candidates: {sorted(missing)}")
    return found


def git_head() -> str | None:
    try:
        return subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    except Exception:
        return None


def run_development_inference() -> None:
    import pymupdf

    candidates = load_candidates()
    pipeline_config = PipelineConfig(
        ocr_enabled=True,
        ocr_dpi=repo_config.OCR_DPI,
        ocr_languages=repo_config.OCR_LANGUAGES,
        tesseract_cmd=repo_config.TESSERACT_CMD,
        tessdata_dir=str(repo_config.TESSDATA_DIR),
    )
    pages: dict[tuple[str, int], dict[str, Any]] = {}
    e1_rows: list[dict[str, Any]] = []
    e2_rows: list[dict[str, Any]] = []
    started = time.perf_counter()
    for case_id, chunk_id in DEV_CASES.items():
        candidate = candidates[chunk_id]
        source_file = str(candidate.get("source_file"))
        page_number = int((candidate.get("source_location") or {}).get("page"))
        key = (source_file, page_number)
        if key not in pages:
            pdf_path = PDF_DIR / source_file
            with pymupdf.open(pdf_path) as document:
                page = document.load_page(page_number - 1)
                page_started = time.perf_counter()
                result = ocr_page(
                    page,
                    document_id=str(candidate.get("document_id")),
                    page_number=page_number,
                    config=pipeline_config,
                    cache_dir=None,
                ).page_result
                layout = detect_financial_table(
                    result.text,
                    result.words,
                    result.width,
                    page=page_number,
                    page_height=result.height,
                    config=pipeline_config,
                )
                pages[key] = {
                    "result": result,
                    "lines": group_words_into_lines(result.words, pipeline_config.line_y_tolerance_ratio),
                    "layout": layout,
                    "elapsed_ms": round((time.perf_counter() - page_started) * 1000, 3),
                    "pdf_sha256": sha256(pdf_path),
                }
        page_data = pages[key]
        e1 = locate_source_row(candidate, page_data["lines"], page_data["layout"])
        e1_record = {
            "case_id": case_id,
            "chunk_id": chunk_id,
            "source_file": source_file,
            "source_page": page_number,
            "pdf_sha256": page_data["pdf_sha256"],
            "candidate_row_label": (candidate.get("context") or {}).get("row_label"),
            "candidate_values": [value.get("raw_value") for value in (candidate.get("context") or {}).get("values") or []],
            "candidate_bbox": (candidate.get("source_location") or {}).get("bbox"),
            "ocr_page_width": page_data["result"].width,
            "ocr_page_height": page_data["result"].height,
            "ocr_mean_confidence": page_data["result"].mean_confidence,
            "ocr_elapsed_ms_shared_page": page_data["elapsed_ms"],
            **e1,
        }
        e2 = align_header_value_period(candidate, page_data["lines"], page_data["result"].width, e1_record)
        e2_record = {
            "case_id": case_id,
            "chunk_id": chunk_id,
            "source_file": source_file,
            "source_page": page_number,
            "original_evidence_periods": (candidate.get("context") or {}).get("evidence_periods") or [],
            **e2,
        }
        e1_rows.append(e1_record)
        e2_rows.append(e2_record)

    write_jsonl(E1_OUTPUT, e1_rows)
    write_jsonl(E2_OUTPUT, e2_rows)
    manifest = {
        "method_version": "E1_E2_DEV_V1",
        "phase": "INFERENCE_COMPLETE_BEFORE_REFERENCE_ACCESS",
        "development_cases": DEV_CASES,
        "input_policy": "FROZEN_CANDIDATE_PLUS_SOURCE_PDF_ONLY",
        "query_or_gold_used": False,
        "pool": {"path": str(POOL.relative_to(ROOT)), "sha256": sha256(POOL)},
        "lock": {"path": str(LOCK.relative_to(ROOT)), "sha256": sha256(LOCK)},
        "pdf_pages_processed": len(pages),
        "ocr_config": {
            "dpi": pipeline_config.ocr_dpi,
            "languages": list(pipeline_config.ocr_languages),
            "psm": pipeline_config.tesseract_psm,
            "oem": pipeline_config.tesseract_oem,
            "autorotate": pipeline_config.ocr_autorotate,
            "deskew": pipeline_config.ocr_deskew,
            "thresholding": pipeline_config.ocr_thresholding,
        },
        "thresholds": {
            "row_total": 0.80,
            "row_value": 0.75,
            "row_label_or_bbox": [0.70, 0.60],
            "unique_margin": 0.10,
            "child_header_x_tolerance_page_ratio": 0.08,
            "child_search_lines": 8,
            "parent_search_lines": 4,
        },
        "outputs": {
            E1_OUTPUT.name: sha256(E1_OUTPUT),
            E2_OUTPUT.name: sha256(E2_OUTPUT),
        },
        "git_head": git_head(),
        "script_sha256": sha256(Path(__file__).resolve()),
        "config_sha256": sha256(ROOT / "config.py"),
        "elapsed_ms": round((time.perf_counter() - started) * 1000, 3),
    }
    write_json(MANIFEST_OUTPUT, manifest)


def parse_reference_periods(value: str) -> list[tuple[str, ...]]:
    periods = []
    for item in value.split(";"):
        item = item.strip()
        label = re.sub(r"^(?:RANGE|POINT|YEAR)\s+", "", item).strip()
        if not label:
            continue
        period = evidence_period_from_label(label)
        key = period_key(period.to_dict())
        if key is not None:
            periods.append(key)
    return sorted(set(periods))


def run_development_evaluation() -> None:
    if not E1_OUTPUT.is_file() or not E2_OUTPUT.is_file() or not MANIFEST_OUTPUT.is_file():
        raise RuntimeError("Inference outputs must exist before reference evaluation")
    manifest = json.loads(MANIFEST_OUTPUT.read_text(encoding="utf-8"))
    if manifest.get("phase") != "INFERENCE_COMPLETE_BEFORE_REFERENCE_ACCESS":
        raise RuntimeError("Inference/reference separation marker missing")
    if manifest["outputs"].get(E1_OUTPUT.name) != sha256(E1_OUTPUT) or manifest["outputs"].get(E2_OUTPUT.name) != sha256(E2_OUTPUT):
        raise RuntimeError("Inference outputs changed before reference evaluation")

    e1 = {row["case_id"]: row for row in read_jsonl(E1_OUTPUT)}
    e2 = {row["case_id"]: row for row in read_jsonl(E2_OUTPUT)}
    with S5_REFERENCE.open("r", encoding="utf-8", newline="") as stream:
        s5 = {row["case_id"]: row for row in csv.DictReader(stream)}
    rows = []
    for case_id in DEV_CASES:
        reference = s5[S5_BY_CASE[case_id]]
        predicted_keys = sorted(tuple(value) for value in e2[case_id].get("canonical_period_keys") or [])
        expected_keys = parse_reference_periods(reference["source_periods_verified"])
        e1_agreement = bool(
            e1[case_id]["status"] == "PASS"
            and e1[case_id]["source_file"] == reference["source_file"]
            and int(e1[case_id]["source_page"]) == int(reference["page"])
        )
        e2_exact = bool(e2[case_id]["status"] == "PASS" and predicted_keys == expected_keys)
        rows.append({
            "case_id": case_id,
            "chunk_id": DEV_CASES[case_id],
            "reference_case_id": S5_BY_CASE[case_id],
            "reference_status": reference["pdf_verification_status"],
            "e1_status": e1[case_id]["status"],
            "e1_row_localized": e1[case_id]["row_localized"],
            "e1_table_region_localized": e1[case_id]["table_region_localized"],
            "e1_reference_page_agreement": e1_agreement,
            "e2_status": e2[case_id]["status"],
            "e2_failure_reason": e2[case_id].get("failure_reason"),
            "predicted_period_keys": json.dumps(predicted_keys, ensure_ascii=False),
            "reference_period_keys": json.dumps(expected_keys, ensure_ascii=False),
            "e2_exact_period_set_match": e2_exact,
        })
    with EVALUATION_OUTPUT.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    summary = {
        "classification": "DEVELOPMENT_FEASIBILITY_EXPERIMENT",
        "case_count": len(rows),
        "e1_pass": sum(row["e1_status"] == "PASS" for row in rows),
        "e1_reference_page_agreement": sum(row["e1_reference_page_agreement"] for row in rows),
        "e2_pipeline_pass": sum(row["e2_status"] == "PASS" for row in rows),
        "e2_exact_period_set_match": sum(row["e2_exact_period_set_match"] for row in rows),
        "all_e1_pass": all(row["e1_status"] == "PASS" for row in rows),
        "all_e2_exact": all(row["e2_exact_period_set_match"] for row in rows),
        "reference_accessed_only_after_inference_freeze": True,
        "inference_output_hashes": manifest["outputs"],
        "evaluation_output": EVALUATION_OUTPUT.name,
    }
    write_json(SUMMARY_OUTPUT, summary)


# ---------------------------------------------------------------------------
# Unified full-candidate SG-STR implementation (C1-C8)
# ---------------------------------------------------------------------------

GOLD = ROOT / "data/gold/rq1/candidate_provenance.jsonl"
FINAL_SOURCE_EVIDENCE = OUT / "rq1c_source_evidence.jsonl"
FINAL_DECISIONS = OUT / "rq1c_final_decisions.jsonl"
FINAL_MANIFEST = OUT / "rq1c_final_manifest.json"
FINAL_EVALUATION = OUT / "rq1c_final_evaluation.csv"
FINAL_SUMMARY = OUT / "rq1c_final_summary.json"
FINAL_INTEGRITY_PRE = OUT / "rq1c_final_integrity_pre.json"
FINAL_INTEGRITY_POST = OUT / "rq1c_final_integrity_post.json"

def canonical_keys(periods: list[dict[str, Any]]) -> list[tuple[str, ...]]:
    keys = {period_key(period) for period in periods}
    return sorted(key for key in keys if key is not None)


def load_unique_candidates() -> tuple[dict[str, dict[str, Any]], int]:
    candidates: dict[str, dict[str, Any]] = {}
    signatures: dict[str, str] = {}
    conflicts = 0
    for query_row in read_jsonl(POOL):
        for candidate in query_row.get("candidates") or []:
            chunk_id = str(candidate.get("chunk_id"))
            relevant = {
                key: candidate.get(key)
                for key in (
                    "chunk_id", "document_id", "source_file", "source_location",
                    "chunk_type", "text", "context", "document_metadata",
                )
            }
            signature = json.dumps(relevant, ensure_ascii=False, sort_keys=True)
            if chunk_id in signatures and signatures[chunk_id] != signature:
                conflicts += 1
            elif chunk_id not in candidates:
                candidates[chunk_id] = candidate
                signatures[chunk_id] = signature
    return candidates, conflicts


def parent_signature(parent: dict[str, Any] | None) -> tuple[Any, ...] | None:
    if not parent:
        return None
    return tuple(parent.get(key) for key in (
        "semantic", "quarter", "raw", "left", "right", "top", "bottom"
    ))


def direct_child_range(header: dict[str, Any]) -> tuple[str, ...] | None:
    if header.get("period_type") not in {"QUARTER", "PERIOD_RANGE"}:
        return None
    label = str(header.get("normalized") or "")
    period = evidence_period_from_label(
        label,
        raw_text=str(header.get("raw") or label),
        role="TABLE_PERIOD",
        source="PDF_TABLE_CHILD_HEADER",
    ).to_dict()
    key = period_key(period)
    return key if key and key[0] == "RANGE" else None


def emitted_period_key(item: dict[str, Any]) -> tuple[str, ...] | None:
    period = item.get("period")
    return period_key(period) if period else None


def strong_parent_scope_evidence(item: dict[str, Any]) -> bool:
    parent = item.get("parent_header") or {}
    child = item.get("child_header") or {}
    scope = parent.get("scope_bbox") or {}
    if parent.get("scope_verified") is not True:
        return False
    if parent.get("scope_source") not in {
        "PDF_RULED_CELL_GEOMETRY", "PDF_MERGED_CELL_GEOMETRY"
    }:
        return False
    if scope.get("left") is None or scope.get("right") is None:
        return False
    center = child.get("center_x")
    if center is None:
        box = child.get("bbox") or {}
        if box.get("left") is None or box.get("right") is None:
            return False
        center = (float(box["left"]) + float(box["right"])) / 2
    return float(scope["left"]) <= float(center) <= float(scope["right"])


def c8_parent_group_coverage(e2: dict[str, Any]) -> dict[str, Any]:
    evidence = e2.get("alignment_evidence") or []
    if not evidence or not any(item.get("parent_header") for item in evidence):
        return {
            "passed": True, "status": "C8_NOT_APPLICABLE",
            "reason": None, "details": "NO_PARENT_DERIVED_PERIOD_USED",
            "parent_group_checks": [],
        }
    explicit_dependency_flags = [
        item.get("parent_membership_required")
        for item in evidence if item.get("parent_header")
    ]
    if explicit_dependency_flags and all(flag is False for flag in explicit_dependency_flags):
        return {
            "passed": True, "status": "C8_NOT_APPLICABLE",
            "reason": None, "details": "ALL_PERIODS_HAVE_INDEPENDENT_DIRECT_CHILD_EVIDENCE",
            "parent_group_checks": [],
        }
    signatures = [parent_signature(item.get("parent_header")) for item in evidence]
    scoped_membership_available = any(
        (item.get("parent_header") or {}).get(
            "expected_membership_verification_status"
        ) is not None
        or (item.get("parent_header") or {}).get("expected_child_ordinals") is not None
        for item in evidence
    )
    if any(signature is None for signature in signatures) and not scoped_membership_available:
        return {
            "passed": False,
            "status": "C8_BLOCKED",
            "reason": "INCOMPLETE_PARENT_GROUP_COVERAGE",
            "details": "SOME_CHILD_COLUMNS_HAVE_NO_PARENT_ASSIGNMENT",
            "parent_group_checks": [],
        }
    positions: dict[tuple[Any, ...], list[int]] = {}
    for index, signature in enumerate(signatures):
        if signature is None:
            child = evidence[index].get("child_header") or {}
            if not (
                evidence[index].get("period")
                and child.get("bbox")
                and (child.get("normalized") or child.get("relative_semantic"))
            ):
                return {
                    "passed": False,
                    "status": "C8_BLOCKED",
                    "reason": "INCOMPLETE_PARENT_GROUP_COVERAGE",
                    "details": "UNPARENTED_COLUMN_HAS_NO_COMPLETE_DIRECT_CHILD_HEADER",
                    "column_index": index,
                    "parent_group_checks": [],
                }
            continue
        positions.setdefault(signature, []).append(index)
    membership_checks = []
    for signature, indices in positions.items():
        parent = evidence[indices[0]].get("parent_header") or {}
        dependency_required = any(
            evidence[index].get("parent_membership_required") is not False
            for index in indices
        )
        if not dependency_required:
            continue
        expected_raw = parent.get("expected_child_ordinals")
        covered_raw = parent.get("covered_column_ordinals")
        verification_status = parent.get("expected_membership_verification_status")
        # Backward-compatible fixtures with an explicit expected set are
        # treated as verified. New inference producers must emit the status.
        if verification_status is None and expected_raw is not None:
            verification_status = "VERIFIED"
        assigned = sorted(indices)
        assigned_path_ids = sorted({
            str(evidence[index].get("header_path_id"))
            for index in indices if evidence[index].get("header_path_id")
        })
        if verification_status != "VERIFIED" or expected_raw is None:
            check = {
                "parent_signature": list(signature),
                "expected_membership": {
                    "ordinals": None,
                    "source": parent.get("expected_membership_source"),
                    "evidence_ids": parent.get("expected_membership_evidence_ids") or [],
                    "verification_status": verification_status or "UNVERIFIED",
                },
                "observed_coverage": {
                    "ordinals": sorted({int(value) for value in (covered_raw or [])}),
                    "evidence_ids": parent.get("coverage_evidence_ids") or [],
                },
                "assigned_membership": {
                    "ordinals": assigned,
                    "header_path_ids": assigned_path_ids,
                },
                "c8_status": "C8_UNVERIFIED",
            }
            membership_checks.append(check)
            return {
                "passed": False,
                "status": "C8_UNVERIFIED",
                "reason": "INCOMPLETE_PARENT_GROUP_COVERAGE",
                "details": "EXPECTED_PARENT_MEMBERSHIP_UNVERIFIED",
                "parent_group_checks": membership_checks,
                "membership_checks": membership_checks,
            }
        expected = sorted({int(value) for value in expected_raw})
        covered = sorted({int(value) for value in (covered_raw or [])})
        check = {
            "parent_signature": list(signature),
            "expected_membership": {
                "ordinals": expected,
                "source": parent.get("expected_membership_source"),
                "evidence_ids": parent.get("expected_membership_evidence_ids") or [],
                "verification_status": "VERIFIED",
            },
            "observed_coverage": {
                "ordinals": covered,
                "evidence_ids": parent.get("coverage_evidence_ids") or [],
            },
            "assigned_membership": {
                "ordinals": assigned,
                "header_path_ids": assigned_path_ids,
            },
            "c8_status": "C8_PASSED" if expected == covered == assigned else "C8_BLOCKED",
        }
        membership_checks.append(check)
        if not expected or expected != covered or expected != assigned:
            return {
                "passed": False,
                "status": "C8_BLOCKED",
                "reason": "INCOMPLETE_PARENT_GROUP_COVERAGE",
                "details": "PARENT_EXPECTED_COVERED_ASSIGNED_MEMBERSHIP_MISMATCH",
                "parent_group_checks": membership_checks,
                "membership_checks": membership_checks,
            }
    for indices in positions.values():
        if indices != list(range(min(indices), max(indices) + 1)):
            return {
                "passed": False,
                "status": "C8_BLOCKED",
                "reason": "INCOMPLETE_PARENT_GROUP_COVERAGE",
                "details": "PARENT_GROUP_IS_NOT_CONTIGUOUS",
                "parent_group_checks": membership_checks,
            }
    if len(positions) == 1 and len(evidence) > 1:
        relations = []
        for item in evidence:
            direct = direct_child_range(item.get("child_header") or {})
            emitted = emitted_period_key(item)
            relations.append(None if direct is None else direct == emitted)
        explicit = [relation for relation in relations if relation is not None]
        if explicit and any(explicit) and not all(explicit):
            return {
                "passed": False,
                "status": "C8_BLOCKED",
                "reason": "INCOMPLETE_PARENT_GROUP_COVERAGE",
                "details": "SINGLE_PARENT_PARTLY_MATCHES_MULTIPLE_EXPLICIT_CHILD_GROUPS",
                "direct_parent_agreement_by_column": relations,
                "parent_group_checks": membership_checks,
            }
    return {
        "passed": True,
        "status": "C8_PASSED" if membership_checks else "C8_NOT_APPLICABLE",
        "reason": None,
        "details": (
            "ALL_REQUIRED_PARENT_GROUP_MEMBERSHIPS_ARE_VERIFIED_AND_COMPLETE"
            if membership_checks else "NO_PARENT_DERIVED_PERIOD_REQUIRES_MEMBERSHIP_CHECK"
        ),
        "parent_group_count": len(positions),
        "parent_group_checks": membership_checks,
        "membership_checks": membership_checks,
    }


def c7_child_parent_conflict(e2: dict[str, Any]) -> dict[str, Any]:
    conflicts = []
    for index, item in enumerate(e2.get("alignment_evidence") or []):
        if not item.get("parent_header"):
            continue
        direct = direct_child_range(item.get("child_header") or {})
        emitted = emitted_period_key(item)
        if direct is None or emitted is None or direct == emitted:
            continue
        strong_scope = strong_parent_scope_evidence(item)
        conflicts.append({
            "column_index": index,
            "child_header": item.get("child_header"),
            "parent_header": item.get("parent_header"),
            "direct_child_period_key": direct,
            "parent_derived_period_key": emitted,
            "strong_parent_scope_evidence": strong_scope,
        })
    if any(not item["strong_parent_scope_evidence"] for item in conflicts):
        return {
            "passed": False,
            "reason": "CHILD_PARENT_PERIOD_CONFLICT",
            "details": "EXPLICIT_CHILD_RANGE_CONFLICT_WITHOUT_VERIFIED_PARENT_SCOPE",
            "conflicts": conflicts,
        }
    return {
        "passed": True,
        "reason": None,
        "details": "NO_UNSUPPORTED_EXPLICIT_CHILD_RANGE_OVERRIDE",
        "conflicts": conflicts,
    }


def self_check_constraints() -> None:
    child_q2 = {
        "period_type": "QUARTER", "normalized": "2025-Q2",
        "raw": "Quy II nam 2025", "center_x": 100,
    }
    child_h1 = {
        "period_type": "PERIOD_RANGE", "normalized": "2025-H1",
        "raw": "6 thang dau nam 2025", "center_x": 200,
    }
    parent = {
        "semantic": "QUARTER", "quarter": 2, "raw": "Quy II",
        "left": 50, "right": 80, "top": 10, "bottom": 20,
        "expected_child_ordinals": [0, 1],
        "covered_column_ordinals": [0, 1],
        "expected_membership_source": "SYNTHETIC_VERIFIED_PARENT_GROUP",
        "expected_membership_verification_status": "VERIFIED",
    }
    q2_period = {"type": "RANGE", "start": "2025-04-01", "end": "2025-06-30"}
    mixed = {"alignment_evidence": [
        {"child_header": child_q2, "parent_header": parent, "period": q2_period},
        {"child_header": child_h1, "parent_header": parent, "period": q2_period},
    ]}
    assert c8_parent_group_coverage(mixed)["passed"] is False
    parent = dict(
        parent,
        expected_child_ordinals=[0],
        covered_column_ordinals=[0],
    )
    parent_2 = dict(
        parent,
        raw="Quy II group 2", left=150, right=180,
        expected_child_ordinals=[1], covered_column_ordinals=[1],
    )
    complete_but_conflicting = {"alignment_evidence": [
        {"child_header": child_q2, "parent_header": parent, "period": q2_period},
        {"child_header": child_h1, "parent_header": parent_2, "period": q2_period},
    ]}
    assert c8_parent_group_coverage(complete_but_conflicting)["passed"] is True
    assert c7_child_parent_conflict(complete_but_conflicting)["passed"] is False


def constraint_defaults(detail: str) -> dict[str, Any]:
    return {"passed": True, "reason": None, "details": detail}


def make_final_decision(candidate: dict[str, Any], e1: dict[str, Any] | None,
                        e2: dict[str, Any] | None) -> dict[str, Any]:
    context = candidate.get("context") or {}
    original = canonical_keys(context.get("evidence_periods") or [])
    predicted = sorted(tuple(item) for item in (e2 or {}).get("canonical_period_keys") or [])
    c8 = {
        **constraint_defaults("NOT_APPLICABLE"),
        "status": "C8_NOT_APPLICABLE",
        "parent_group_checks": [],
    }
    c7 = constraint_defaults("NOT_APPLICABLE")
    if candidate.get("chunk_type") != "table_row":
        decision, reason = "SKIP", "UNSUPPORTED_NON_TABLE_CHUNK"
    elif e1 is None or e2 is None:
        decision, reason = "ABSTAIN", "MISSING_SOURCE_FILE_OR_PAGE"
    elif e1.get("status") != "PASS":
        decision, reason = "ABSTAIN", e1.get("failure_reason") or "E1_FAILED"
    elif e2.get("status") != "PASS" or not predicted:
        decision, reason = "ABSTAIN", e2.get("failure_reason") or "E2_EMPTY_RESULT"
    else:
        c8 = c8_parent_group_coverage(e2)
        if not c8["passed"]:
            c7 = {
                "passed": False,
                "reason": "NOT_EVALUATED_AFTER_C8_FAILURE",
                "details": "C8_PRECEDES_C7",
            }
            decision, reason = "ABSTAIN", str(c8["reason"])
        else:
            c7 = c7_child_parent_conflict(e2)
            if not c7["passed"]:
                decision, reason = "ABSTAIN", str(c7["reason"])
            elif predicted == original:
                decision, reason = "KEEP_VERIFIED", "SOURCE_PERIODS_AGREE_WITH_EXTRACTED"
            else:
                decision, reason = "RECONCILE", "SOURCE_PERIODS_DIFFER_FROM_EXTRACTED"
    final = predicted if decision == "RECONCILE" else original
    return {
        "chunk_id": str(candidate.get("chunk_id")),
        "document_id": candidate.get("document_id"),
        "source_file": candidate.get("source_file"),
        "source_page": (candidate.get("source_location") or {}).get("page"),
        "chunk_type": candidate.get("chunk_type"),
        "method_version": "SG_STR_C1_C8_FINAL_V1",
        "decision": decision,
        "reason": reason,
        "original_period_keys": original,
        "predicted_source_period_keys": predicted,
        "final_period_keys": final,
        "constraints": {"c8_parent_group_coverage": c8, "c7_child_parent_conflict": c7},
    }


def integrity_snapshot(label: str) -> dict[str, Any]:
    lock = json.loads(LOCK.read_text(encoding="utf-8"))
    pool_hash = sha256(POOL)
    expected = lock.get("pool_sha256") or lock.get("candidate_file_sha256")
    return {
        "classification": "OBSERVED",
        "label": label,
        "pool": {"path": str(POOL.relative_to(ROOT)), "sha256": pool_hash,
                 "expected_lock_sha256": expected, "matches_lock": pool_hash == expected},
        "lock": {"path": str(LOCK.relative_to(ROOT)), "sha256": sha256(LOCK),
                 "state": lock.get("state"), "status": lock.get("status")},
        "integrity_ok": pool_hash == expected,
    }


def extract_source_evidence_from_pdfs(
    candidates: dict[str, dict[str, Any]],
) -> tuple[dict[str, dict[str, Any]], dict[str, dict[str, Any]], list[dict[str, Any]]]:
    import pymupdf

    pipeline_config = PipelineConfig(
        ocr_enabled=True,
        ocr_dpi=repo_config.OCR_DPI,
        ocr_languages=repo_config.OCR_LANGUAGES,
        tesseract_cmd=repo_config.TESSERACT_CMD,
        tessdata_dir=str(repo_config.TESSDATA_DIR),
    )
    grouped: dict[tuple[str, int], list[dict[str, Any]]] = defaultdict(list)
    for candidate in candidates.values():
        if candidate.get("chunk_type") != "table_row":
            continue
        source_file = str(candidate.get("source_file") or "")
        page = (candidate.get("source_location") or {}).get("page")
        if source_file and page is not None:
            grouped[(source_file, int(page))].append(candidate)
    e1_by_id: dict[str, dict[str, Any]] = {}
    e2_by_id: dict[str, dict[str, Any]] = {}
    page_errors = []
    items = sorted(grouped.items())
    for page_index, ((source_file, page_number), page_candidates) in enumerate(items, 1):
        page_started = time.perf_counter()
        pdf_path = PDF_DIR / source_file
        try:
            if not pdf_path.is_file():
                raise FileNotFoundError(str(pdf_path))
            with pymupdf.open(pdf_path) as document:
                page = document.load_page(page_number - 1)
                page_result = ocr_page(
                    page,
                    document_id=str(page_candidates[0].get("document_id")),
                    page_number=page_number,
                    config=pipeline_config,
                    cache_dir=None,
                ).page_result
            lines = group_words_into_lines(
                page_result.words, pipeline_config.line_y_tolerance_ratio
            )
            layout = detect_financial_table(
                page_result.text, page_result.words, page_result.width,
                page=page_number, page_height=page_result.height, config=pipeline_config,
            )
            pdf_hash = sha256(pdf_path)
            elapsed = round((time.perf_counter() - page_started) * 1000, 3)
            for candidate in sorted(page_candidates, key=lambda row: str(row.get("chunk_id"))):
                chunk_id = str(candidate.get("chunk_id"))
                e1 = locate_source_row(candidate, lines, layout)
                e1_record = {
                    "chunk_id": chunk_id,
                    "source_file": source_file,
                    "source_page": page_number,
                    "pdf_sha256": pdf_hash,
                    "candidate_row_label": (candidate.get("context") or {}).get("row_label"),
                    "candidate_values": [
                        value.get("raw_value")
                        for value in (candidate.get("context") or {}).get("values") or []
                    ],
                    "candidate_bbox": (candidate.get("source_location") or {}).get("bbox"),
                    "ocr_page_width": page_result.width,
                    "ocr_page_height": page_result.height,
                    "ocr_mean_confidence": page_result.mean_confidence,
                    "ocr_elapsed_ms_shared_page": elapsed,
                    **e1,
                }
                e2 = align_header_value_period(candidate, lines, page_result.width, e1_record)
                e2_record = {
                    "chunk_id": chunk_id,
                    "source_file": source_file,
                    "source_page": page_number,
                    "original_evidence_periods":
                        (candidate.get("context") or {}).get("evidence_periods") or [],
                    **e2,
                }
                e1_by_id[chunk_id] = e1_record
                e2_by_id[chunk_id] = e2_record
        except Exception as error:
            page_errors.append({
                "source_file": source_file,
                "source_page": page_number,
                "error_type": type(error).__name__,
                "error": str(error),
                "candidate_count": len(page_candidates),
            })
        print(
            f"RQ1C_PAGE {page_index}/{len(items)} {source_file} p{page_number} "
            f"candidates={len(page_candidates)}",
            flush=True,
        )
    return e1_by_id, e2_by_id, page_errors


def run_final_inference() -> None:
    self_check_constraints()
    pre = integrity_snapshot("RQ1C_FINAL_PRE")
    write_json(FINAL_INTEGRITY_PRE, pre)
    if not pre["integrity_ok"]:
        raise RuntimeError("Frozen pool/lock integrity check failed")
    candidates, duplicate_conflicts = load_unique_candidates()
    started = time.perf_counter()
    e1_by_id, e2_by_id, page_errors = extract_source_evidence_from_pdfs(candidates)
    source_mode = "FROZEN_CANDIDATE_PLUS_SOURCE_PDF"

    evidence_rows = []
    decisions = []
    for chunk_id in sorted(candidates):
        candidate = candidates[chunk_id]
        e1 = e1_by_id.get(chunk_id)
        e2 = e2_by_id.get(chunk_id)
        if candidate.get("chunk_type") == "table_row" and e1 is not None and e2 is not None:
            evidence_rows.append({
                "chunk_id": chunk_id,
                "source_file": candidate.get("source_file"),
                "source_page": (candidate.get("source_location") or {}).get("page"),
                "e1": e1,
                "e2": e2,
            })
        decisions.append(make_final_decision(candidate, e1, e2))
    if len(decisions) != 841:
        raise RuntimeError(f"Expected 841 decisions, got {len(decisions)}")
    if len(evidence_rows) != 345:
        raise RuntimeError(f"Expected 345 table evidence rows, got {len(evidence_rows)}")
    write_jsonl(FINAL_SOURCE_EVIDENCE, evidence_rows)
    write_jsonl(FINAL_DECISIONS, decisions)
    counts = Counter(row["decision"] for row in decisions)
    manifest = {
        "method_version": "SG_STR_C1_C8_FINAL_V1",
        "phase": "INFERENCE_COMPLETE_BEFORE_GOLD_ACCESS",
        "input_policy": source_mode,
        "query_or_gold_used": False,
        "constraint_order": ["C1", "C2", "C3", "C4", "C5", "C8", "C7", "C6"],
        "candidate_count": len(decisions),
        "table_candidate_count": len(evidence_rows),
        "duplicate_candidate_content_conflicts": duplicate_conflicts,
        "page_errors": page_errors,
        "decision_counts_pre_gold": {
            key: counts.get(key, 0)
            for key in ("SKIP", "KEEP_VERIFIED", "RECONCILE", "ABSTAIN")
        },
        "pool": {"path": str(POOL.relative_to(ROOT)), "sha256": sha256(POOL)},
        "lock": {"path": str(LOCK.relative_to(ROOT)), "sha256": sha256(LOCK)},
        "outputs": {
            FINAL_SOURCE_EVIDENCE.name: sha256(FINAL_SOURCE_EVIDENCE),
            FINAL_DECISIONS.name: sha256(FINAL_DECISIONS),
        },
        "script_sha256": sha256(Path(__file__).resolve()),
        "git_head": git_head(),
        "elapsed_ms": round((time.perf_counter() - started) * 1000, 3),
    }
    write_json(FINAL_MANIFEST, manifest)


def verify_final_inference() -> dict[str, Any]:
    if not all(path.is_file() for path in (
        FINAL_SOURCE_EVIDENCE, FINAL_DECISIONS, FINAL_MANIFEST
    )):
        raise RuntimeError("Complete final inference outputs are required")
    manifest = json.loads(FINAL_MANIFEST.read_text(encoding="utf-8"))
    if manifest.get("phase") != "INFERENCE_COMPLETE_BEFORE_GOLD_ACCESS":
        raise RuntimeError("Inference/Gold separation marker missing")
    if manifest.get("script_sha256") != sha256(Path(__file__).resolve()):
        raise RuntimeError("Unified runner changed after inference")
    for path in (FINAL_SOURCE_EVIDENCE, FINAL_DECISIONS):
        if manifest.get("outputs", {}).get(path.name) != sha256(path):
            raise RuntimeError(f"Inference output hash mismatch: {path.name}")
    return manifest


def abstain_diagnostic(e2: dict[str, Any] | None, reason: str) -> str:
    """Refine the coarse E2 abstention without using Gold provenance."""
    if reason != "TEMPORAL_HYPOTHESIS_INCOMPLETE" or not e2:
        return reason
    child_types = [item.get("period_type") for item in e2.get("child_headers") or []]
    if len(child_types) == 2 and set(child_types) == {"POINT_IN_TIME"}:
        return "NO_DURATION_PARENT_FOR_POINT_ENDPOINTS"
    if len(child_types) == 2 and set(child_types) == {"YEAR"}:
        return "NO_DURATION_PARENT_FOR_YEAR_HEADERS"
    if len(child_types) == 4 and set(child_types) == {"YEAR"}:
        return "YTD_PARENT_WITHOUT_QUARTER"
    return reason


def run_final_evaluation() -> None:
    manifest = verify_final_inference()
    decisions = {row["chunk_id"]: row for row in read_jsonl(FINAL_DECISIONS)}
    evidence = {row["chunk_id"]: row for row in read_jsonl(FINAL_SOURCE_EVIDENCE)}
    gold_rows = {row["chunk_id"]: row for row in read_jsonl(GOLD)}
    if set(decisions) != set(gold_rows):
        raise RuntimeError("Candidate universe differs between inference and Gold")
    evaluation_rows = []
    abstain_counts: Counter[tuple[str, str]] = Counter()
    diagnostic_counts: Counter[str] = Counter()
    for chunk_id in sorted(decisions):
        decision = decisions[chunk_id]
        gold = gold_rows[chunk_id]
        gold_keys = canonical_keys((gold.get("gold_provenance") or {}).get("evidence_periods") or [])
        original = sorted(tuple(item) for item in decision["original_period_keys"])
        predicted = sorted(tuple(item) for item in decision["predicted_source_period_keys"])
        final = sorted(tuple(item) for item in decision["final_period_keys"])
        originally_correct = original == gold_keys
        final_correct = final == gold_keys
        corrected = bool(
            decision["chunk_type"] == "table_row" and not originally_correct
            and decision["decision"] == "RECONCILE" and final_correct
        )
        false_correction = bool(
            decision["chunk_type"] == "table_row" and originally_correct
            and decision["decision"] == "RECONCILE" and not final_correct
        )
        wrong_reconcile = bool(
            decision["chunk_type"] == "table_row"
            and decision["decision"] == "RECONCILE" and not final_correct
        )
        if decision["decision"] == "ABSTAIN":
            reason = str(decision["reason"])
            stage = "E1" if reason in {
                "NO_UNIQUE_ROW_MATCH", "TABLE_REGION_NOT_LOCALIZED", "E1_FAILED"
            } else "CONSTRAINT" if reason in {
                "INCOMPLETE_PARENT_GROUP_COVERAGE", "CHILD_PARENT_PERIOD_CONFLICT"
            } else "PAGE" if reason.startswith(("PAGE_PROCESSING_ERROR", "MISSING_SOURCE")) else "E2"
            abstain_counts[(stage, reason)] += 1
            diagnostic_counts[abstain_diagnostic(
                (evidence.get(chunk_id) or {}).get("e2"), reason
            )] += 1
        evaluation_rows.append({
            "chunk_id": chunk_id,
            "chunk_type": decision["chunk_type"],
            "decision": decision["decision"],
            "reason": decision["reason"],
            "originally_temporally_correct": originally_correct,
            "final_temporally_correct": final_correct,
            "corrected_table_mismatch": corrected,
            "false_correction_of_correct_table": false_correction,
            "wrong_reconcile": wrong_reconcile,
            "original_period_keys": json.dumps(original, ensure_ascii=False),
            "predicted_source_period_keys": json.dumps(predicted, ensure_ascii=False),
            "gold_period_keys": json.dumps(gold_keys, ensure_ascii=False),
        })
    with FINAL_EVALUATION.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(evaluation_rows[0]))
        writer.writeheader()
        writer.writerows(evaluation_rows)
    table_rows = [row for row in evaluation_rows if row["chunk_type"] == "table_row"]
    mismatches = [row for row in table_rows if not row["originally_temporally_correct"]]
    correct_tables = [row for row in table_rows if row["originally_temporally_correct"]]
    counts = Counter(row["decision"] for row in evaluation_rows)
    breakdown = [
        {"stage": stage, "reason": reason, "count": count}
        for (stage, reason), count in sorted(
            abstain_counts.items(), key=lambda item: (-item[1], item[0])
        )
    ]
    summary = {
        "classification": "RQ1C_FINAL_POSTHOC_EVALUATION",
        "method_version": manifest["method_version"],
        "candidate_count": len(evaluation_rows),
        "decision_counts": {
            key: counts.get(key, 0)
            for key in ("SKIP", "KEEP_VERIFIED", "RECONCILE", "ABSTAIN")
        },
        "table_candidate_count": len(table_rows),
        "table_temporally_correct_before": len(correct_tables),
        "table_temporal_mismatch_count": len(mismatches),
        "table_mismatches_corrected": sum(row["corrected_table_mismatch"] for row in mismatches),
        "table_mismatches_reconciled_wrong": sum(row["wrong_reconcile"] for row in mismatches),
        "table_mismatches_abstained": sum(row["decision"] == "ABSTAIN" for row in mismatches),
        "table_mismatches_kept_unresolved": sum(row["decision"] == "KEEP_VERIFIED" for row in mismatches),
        "correct_table_candidates_reconciled": sum(row["decision"] == "RECONCILE" for row in correct_tables),
        "false_corrections_of_correct_tables": sum(row["false_correction_of_correct_table"] for row in correct_tables),
        "wrong_period_emissions_all_tables": sum(row["wrong_reconcile"] for row in table_rows),
        "abstain_breakdown": breakdown,
        "abstain_diagnostic_breakdown": [
            {"reason": reason, "count": count}
            for reason, count in diagnostic_counts.most_common()
        ],
        "reference_accessed_only_after_inference_hash_gate": True,
        "gold_path": str(GOLD.relative_to(ROOT)),
        "gold_sha256": sha256(GOLD),
        "inference_output_hashes": manifest["outputs"],
        "evaluation_output": FINAL_EVALUATION.name,
        "evaluation_sha256": sha256(FINAL_EVALUATION),
    }
    write_json(FINAL_SUMMARY, summary)
    post = integrity_snapshot("RQ1C_FINAL_POST")
    pre = json.loads(FINAL_INTEGRITY_PRE.read_text(encoding="utf-8"))
    post["pool_unchanged_from_pre"] = post["pool"]["sha256"] == pre["pool"]["sha256"]
    post["lock_unchanged_from_pre"] = post["lock"]["sha256"] == pre["lock"]["sha256"]
    write_json(FINAL_INTEGRITY_POST, post)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--phase", choices=("infer", "evaluate"), required=True)
    args = parser.parse_args()
    if args.phase == "infer":
        run_final_inference()
    else:
        run_final_evaluation()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())


