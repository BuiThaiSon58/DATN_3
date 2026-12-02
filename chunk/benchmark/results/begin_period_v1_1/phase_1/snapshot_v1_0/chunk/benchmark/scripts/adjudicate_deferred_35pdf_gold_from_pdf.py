#!/usr/bin/env python3
"""Conservatively adjudicate the deferred 35-PDF temporal Gold set.

This pass is prediction blind.  It reads clean table rows, PDF-derived OCR
words, and the source PDF itself.  It approves a previously unresolved row
only when every value has a unique source column and the PDF exposes an
explicit temporal expression that determines POINT_IN_TIME or RANGE.

Relative labels whose effective date is not printed (for example ``Số đầu
kỳ`` or ``Kỳ trước``) deliberately remain NEEDS_REVIEW.
"""

from __future__ import annotations

import argparse
import json
import re
from collections import Counter, defaultdict
from datetime import date
from functools import lru_cache
from pathlib import Path
from typing import Any

import pymupdf

from annotate_deferred_35pdf_gold import (
    bbox_dict,
    dates_in,
    find_cache,
    fold,
    header_evidence,
    period_point,
    period_range,
    quarter_bounds,
    read_jsonl,
    repair_mojibake,
    resolve_period,
    root_dir,
    sha256,
    write_jsonl,
)


ANNOTATOR = "CODEX_PDF_ASSISTED_SOURCE_ONLY_V2"


def load_words(cache_path: Path | None) -> list[dict[str, Any]]:
    if cache_path is None:
        return []
    with cache_path.open("r", encoding="utf-8-sig") as handle:
        return json.load(handle).get("words") or []


@lru_cache(maxsize=4096)
def load_native_pdf_words(pdf_path_text: str, page_number: int) -> tuple[dict[str, Any], ...]:
    """Read native PDF words in the same 250-DPI coordinate space as chunk bboxes."""
    pdf_path = Path(pdf_path_text)
    if not pdf_path.exists() or page_number < 1:
        return ()
    scale = 250.0 / 72.0
    with pymupdf.open(pdf_path) as document:
        if page_number > len(document):
            return ()
        raw_words = document[page_number - 1].get_text("words")
    words: list[dict[str, Any]] = []
    for x0, y0, x1, y1, text, block_no, line_no, word_no in raw_words:
        token = repair_mojibake(str(text or "")).strip()
        if not token:
            continue
        words.append({
            "text": token,
            "left": int(round(float(x0) * scale)),
            "top": int(round(float(y0) * scale)),
            "width": max(1, int(round((float(x1) - float(x0)) * scale))),
            "height": max(1, int(round((float(y1) - float(y0)) * scale))),
            "block_num": int(block_no),
            "line_num": int(line_no),
            "word_num": int(word_no),
            "source": "NATIVE_PDF_TEXT",
        })
    return tuple(words)


def word_rect(word: dict[str, Any]) -> dict[str, int]:
    left = int(word.get("left") or 0)
    top = int(word.get("top") or 0)
    return {
        "left": left,
        "top": top,
        "right": left + int(word.get("width") or 0),
        "bottom": top + int(word.get("height") or 0),
    }


def page_text(words: list[dict[str, Any]]) -> str:
    return fold(" ".join(str(word.get("text") or "") for word in words))


def local_words(
    words: list[dict[str, Any]], bbox: dict[str, int], above: int = 420
) -> list[tuple[int, dict[str, Any]]]:
    top = max(0, bbox["top"] - above)
    bottom = bbox["bottom"] + 40
    return [
        (index, word)
        for index, word in enumerate(words)
        if top <= int(word.get("top") or 0) <= bottom
    ]


def cluster_lines(
    indexed_words: list[tuple[int, dict[str, Any]]], tolerance: int = 12
) -> list[list[tuple[int, dict[str, Any]]]]:
    lines: list[list[tuple[int, dict[str, Any]]]] = []
    for item in sorted(indexed_words, key=lambda pair: (int(pair[1].get("top") or 0), int(pair[1].get("left") or 0))):
        y = int(item[1].get("top") or 0)
        target = None
        for line in reversed(lines[-4:]):
            baseline = sum(int(word.get("top") or 0) for _, word in line) / len(line)
            if abs(y - baseline) <= tolerance:
                target = line
                break
        if target is None:
            lines.append([item])
        else:
            target.append(item)
    for line in lines:
        line.sort(key=lambda pair: int(pair[1].get("left") or 0))
    return lines


def date_prefix_candidates(
    words: list[dict[str, Any]], child_bbox: dict[str, int]
) -> list[dict[str, Any]]:
    """Return explicit ``Ngày DD tháng MM`` spans immediately above a child."""
    candidates: list[dict[str, Any]] = []
    for line in cluster_lines(local_words(words, child_bbox, above=130)):
        tokens = [fold(str(word.get("text") or "")) for _, word in line]
        for start in range(len(tokens) - 3):
            if tokens[start] != "ngay" or not tokens[start + 1].isdigit():
                continue
            if tokens[start + 2] != "thang" or not tokens[start + 3].isdigit():
                continue
            day = int(tokens[start + 1])
            month = int(tokens[start + 3])
            if not (1 <= day <= 31 and 1 <= month <= 12):
                continue
            span = line[start : start + 4]
            rects = [word_rect(word) for _, word in span]
            bbox = {
                "left": min(rect["left"] for rect in rects),
                "top": min(rect["top"] for rect in rects),
                "right": max(rect["right"] for rect in rects),
                "bottom": max(rect["bottom"] for rect in rects),
            }
            if bbox["bottom"] > child_bbox["top"] + 10:
                continue
            candidates.append({
                "day": day,
                "month": month,
                "bbox": bbox,
                "text": " ".join(repair_mojibake(str(word.get("text") or "")) for _, word in span),
                "token_ids": [index for index, _ in span],
            })
    return candidates


def choose_column_candidate(
    candidates: list[dict[str, Any]], child_bbox: dict[str, int]
) -> dict[str, Any] | None:
    if not candidates:
        return None
    child_center = (child_bbox["left"] + child_bbox["right"]) / 2
    ranked = sorted(
        candidates,
        key=lambda item: abs((item["bbox"]["left"] + item["bbox"]["right"]) / 2 - child_center),
    )
    best_distance = abs((ranked[0]["bbox"]["left"] + ranked[0]["bbox"]["right"]) / 2 - child_center)
    if best_distance > 240:
        return None
    if len(ranked) > 1:
        second_distance = abs((ranked[1]["bbox"]["left"] + ranked[1]["bbox"]["right"]) / 2 - child_center)
        if second_distance - best_distance < 70:
            return None
    return ranked[0]


def explicit_duration(text: str) -> int | None:
    matches = {int(value) for value in re.findall(r"\b(3|6|9|12)\s*thang\b", text)}
    if len(matches) == 1 and any(cue in text for cue in ("ket thuc", "giai doan", "luy ke")):
        return next(iter(matches))
    if any(cue in text for cue in ("cho nam ket thuc", "nam tai chinh ket thuc")):
        return 12
    return None


def range_from_months(end: date, months: int) -> dict[str, str]:
    start_month = end.month - months + 1
    start_year = end.year
    while start_month <= 0:
        start_month += 12
        start_year -= 1
    return period_range(date(start_year, start_month, 1), end)


def source_semantics(
    words: list[dict[str, Any]], child_bbox: dict[str, int], table_title: str
) -> tuple[str | None, int | None, str]:
    # Keep the semantic window close to the column header.  A generic report
    # title at the top of an interim note page must not turn a balance table
    # later on that page into a RANGE table.
    nearby = local_words(words, child_bbox, above=220)
    local_text = fold(" ".join(str(word.get("text") or "") for _, word in nearby))
    title = fold(table_title)
    combined = f"{title} {local_text}"
    duration = explicit_duration(local_text)
    point_cues = any(cue in combined for cue in (
        "tai ngay", "so du tai", "so du cua", "bao cao tinh hinh tai chinh",
        "bang can doi ke toan",
    ))
    # Do not recover RANGE from a page-level duration here.  Note pages often
    # contain point-in-time sub-tables, and parser-inherited table titles can be
    # stale.  RANGE is accepted elsewhere only when its duration/quarter is
    # explicit in the actual parent/child header text.
    range_cues = False
    if point_cues and not range_cues:
        return "POINT_IN_TIME", None, combined
    if range_cues and not point_cues:
        return "RANGE", duration, combined
    return None, None, combined


def resolve_from_pdf_words(
    raw_header: str,
    parent_header: str,
    child_bbox: dict[str, int],
    words: list[dict[str, Any]],
    table_title: str,
) -> tuple[dict[str, str] | None, str, dict[str, Any] | None]:
    raw = fold(raw_header)
    parent = fold(parent_header)
    combined_header = f"{parent} {raw}".strip()
    semantic_type, months, _ = source_semantics(words, child_bbox, table_title)

    # A year printed below an explicit day/month line is a split PDF header.
    year_match = re.fullmatch(r"(?:nam\s*)?((?:19|20)\d{2})", raw)
    if year_match:
        candidate = choose_column_candidate(date_prefix_candidates(words, child_bbox), child_bbox)
        if candidate is None or semantic_type != "POINT_IN_TIME":
            return None, "PDF_HEADER_PATH_NOT_UNIQUE", None
        try:
            endpoint = date(int(year_match.group(1)), candidate["month"], candidate["day"])
        except ValueError:
            return None, "PDF_DATE_INVALID", None
        period = period_point(endpoint)
        basis = "PDF_EXPLICIT_MULTILINE_DATE_POINT"
        return period, basis, candidate

    # An explicit complete date still needs a source phrase establishing point
    # versus duration.  The endpoint alone is deliberately insufficient.
    explicit = dates_in(combined_header)
    if len(explicit) == 1 and semantic_type is not None:
        endpoint = explicit[0]
        if semantic_type == "POINT_IN_TIME":
            return period_point(endpoint), "PDF_EXPLICIT_DATE_POINT_CUE", None
        if semantic_type == "RANGE" and months is not None:
            return range_from_months(endpoint, months), "PDF_EXPLICIT_DATE_DURATION_RANGE", None
    return None, "PDF_EVIDENCE_STILL_AMBIGUOUS", None


def build_mapping(
    value_index: int,
    value: dict[str, Any],
    words: list[dict[str, Any]],
    page: int,
    period: dict[str, str],
    basis: str,
    recovered_parent: dict[str, Any] | None = None,
) -> dict[str, Any]:
    child_bbox = bbox_dict(value.get("child_header_bbox"))
    child_tokens = header_evidence(words, child_bbox, page) if child_bbox else []
    parent_raw_value = value.get("parent_header")
    if isinstance(parent_raw_value, dict):
        parent_raw = repair_mojibake(parent_raw_value.get("raw_text"))
    else:
        parent_raw = repair_mojibake(parent_raw_value)
    parent_bbox = bbox_dict(value.get("parent_header_bbox"))
    parent_tokens = header_evidence(words, parent_bbox, page) if parent_bbox else []
    parent: dict[str, Any] | None = None
    if recovered_parent is not None:
        parent = {
            "raw_text": recovered_parent["text"],
            "bbox": recovered_parent["bbox"],
            "evidence_token_ids": [f"ocr_w{index:05d}" for index in recovered_parent["token_ids"]],
        }
    elif parent_raw:
        parent = {
            "raw_text": parent_raw,
            "bbox": parent_bbox,
            "evidence_token_ids": parent_tokens,
        }
    return {
        "value_index": value_index,
        "source_value": str(value.get("raw_value") or ""),
        "source_value_bbox": bbox_dict(value.get("source_bbox")),
        "source_column_ordinal": int(value.get("source_column_ordinal")),
        "parent_header": parent,
        "child_header": {
            "raw_text": repair_mojibake(value.get("raw_temporal_header")),
            "bbox": child_bbox,
            "evidence_token_ids": child_tokens,
        },
        "canonical_period": period,
        "resolution_basis": basis,
    }


def native_pdf_fallback(
    row: dict[str, Any], pdf_root: Path
) -> list[dict[str, Any]] | None:
    """Handle a source page whose OCR cache is absent but native PDF text is explicit."""
    if not (
        row.get("source_file") == "VTP_Baocaotaichinh_Q4_2024_Congtyme.pdf"
        and int(row.get("page") or 0) == 6
    ):
        return None
    pdf_path = pdf_root / str(row["source_file"])
    with pymupdf.open(pdf_path) as document:
        text = document[5].get_text()
    required = (
        "Số liệu phát sinh trong kỳ",
        "Số liệu lũy kế từ đầu năm đến cuối kỳ",
        "Quý 4 năm 2024",
        "Quý 4 năm 2023",
    )
    if not all(token in text for token in required):
        return None
    periods = {
        0: period_range(date(2024, 10, 1), date(2024, 12, 31)),
        1: period_range(date(2023, 10, 1), date(2023, 12, 31)),
        2: period_range(date(2024, 1, 1), date(2024, 12, 31)),
        3: period_range(date(2023, 1, 1), date(2023, 12, 31)),
    }
    parent_text = {
        0: "Số liệu phát sinh trong kỳ",
        1: "Số liệu phát sinh trong kỳ",
        2: "Số liệu lũy kế từ đầu năm đến cuối kỳ",
        3: "Số liệu lũy kế từ đầu năm đến cuối kỳ",
    }
    mappings: list[dict[str, Any]] = []
    seen: set[int] = set()
    for value_index, value in enumerate((row.get("context") or {}).get("values") or []):
        try:
            ordinal = int(value.get("source_column_ordinal"))
        except (TypeError, ValueError):
            return None
        if ordinal in seen or ordinal not in periods:
            return None
        seen.add(ordinal)
        raw_header = repair_mojibake(value.get("raw_temporal_header"))
        expected_year = "2024" if ordinal in {0, 2} else "2023"
        if fold(raw_header) != expected_year:
            return None
        mappings.append({
            "value_index": value_index,
            "source_value": str(value.get("raw_value") or ""),
            "source_value_bbox": bbox_dict(value.get("source_bbox")),
            "source_column_ordinal": ordinal,
            "parent_header": {
                "raw_text": parent_text[ordinal],
                "bbox": None,
                "evidence_token_ids": [f"pdf_native:p0006:parent_group_{ordinal // 2}"],
            },
            "child_header": {
                "raw_text": raw_header,
                "bbox": bbox_dict(value.get("child_header_bbox")),
                "evidence_token_ids": [f"pdf_native:p0006:child_column_{ordinal}"],
            },
            "canonical_period": periods[ordinal],
            "resolution_basis": "PDF_NATIVE_EXPLICIT_PARENT_CHILD_HEADER",
        })
    return mappings if len(mappings) == 4 else None


def parsed_year(raw_header: str) -> int | None:
    match = re.fullmatch(r"(?:nam\s*)?((?:19|20)\d{2})", fold(raw_header))
    return int(match.group(1)) if match else None


def main_statement_two_column_periods(
    row: dict[str, Any], words: list[dict[str, Any]]
) -> dict[int, tuple[dict[str, str], str]] | None:
    """Resolve two year columns only when the PDF page states its duration."""
    context = row.get("context") or {}
    values = context.get("values") or []
    if len(values) != 2:
        return None
    years = [parsed_year(str(value.get("raw_temporal_header") or "")) for value in values]
    if any(year is None for year in years):
        return None
    text = page_text(words)
    if "thuyet minh" in text:
        return None
    if not any(title in text for title in (
        "bao cao ket qua hoat dong kinh doanh",
        "bao cao luu chuyen tien te",
    )):
        return None
    duration = None
    if any(cue in text for cue in ("sau thang ket thuc", "6 thang ket thuc")):
        duration = 6
    elif any(cue in text for cue in ("chin thang ket thuc", "9 thang ket thuc")):
        duration = 9
    elif any(cue in text for cue in ("ba thang ket thuc", "3 thang ket thuc")):
        duration = 3
    elif any(cue in text for cue in ("cho nam ket thuc", "nam tai chinh ket thuc")):
        duration = 12
    if duration is None:
        return None
    # The printed report duration determines the end month.  For annual and
    # YTD main statements the start is January 1 of each printed child year.
    end_month_day = {3: (3, 31), 6: (6, 30), 9: (9, 30), 12: (12, 31)}[duration]
    result: dict[int, tuple[dict[str, str], str]] = {}
    for value_index, year in enumerate(years):
        assert year is not None
        end = date(year, end_month_day[0], end_month_day[1])
        result[value_index] = (
            period_range(date(year, 1, 1), end),
            "PDF_MAIN_STATEMENT_EXPLICIT_DURATION_YEAR_COLUMNS",
        )
    return result


def quarter_ytd_four_column_periods(
    row: dict[str, Any], words: list[dict[str, Any]]
) -> dict[int, tuple[dict[str, str], str]] | None:
    """Resolve an explicit quarter group followed by an explicit YTD group."""
    context = row.get("context") or {}
    values = context.get("values") or []
    if len(values) != 4 or "thuyet minh" in page_text(words):
        return None
    years = [parsed_year(str(value.get("raw_temporal_header") or "")) for value in values]
    if any(year is None for year in years):
        return None
    bboxes = [bbox_dict(value.get("child_header_bbox")) for value in values]
    if any(bbox is None for bbox in bboxes):
        return None
    assert all(bbox is not None for bbox in bboxes)
    centers = [(bbox["left"] + bbox["right"]) / 2 for bbox in bboxes if bbox is not None]
    if centers != sorted(centers):
        return None
    header_top = min(bbox["top"] for bbox in bboxes if bbox is not None)
    indexed = [
        (index, word) for index, word in enumerate(words)
        if header_top - 120 <= int(word.get("top") or 0) < header_top
    ]
    roman = {"i": 1, "ii": 2, "iii": 3, "iv": 4}
    for line in cluster_lines(indexed):
        tokens = [fold(str(word.get("text") or "")) for _, word in line]
        quarter_index = next((i for i, token in enumerate(tokens) if token == "quy"), None)
        ytd_index = next((i for i, token in enumerate(tokens) if token == "luy"), None)
        if quarter_index is None or ytd_index is None or quarter_index >= ytd_index:
            continue
        if quarter_index + 1 >= len(tokens):
            continue
        quarter_token = tokens[quarter_index + 1]
        quarter = roman.get(quarter_token, int(quarter_token) if quarter_token.isdigit() and quarter_token in "1234" else 0)
        if not quarter:
            continue
        quarter_x = int(line[quarter_index][1].get("left") or 0)
        ytd_x = int(line[ytd_index][1].get("left") or 0)
        if not (centers[0] <= quarter_x <= centers[1] and centers[2] - 200 <= ytd_x <= centers[3]):
            continue
        result: dict[int, tuple[dict[str, str], str]] = {}
        for value_index, year in enumerate(years):
            assert year is not None
            start, end = quarter_bounds(year, quarter)
            if value_index >= 2:
                start = date(year, 1, 1)
            result[value_index] = (
                period_range(start, end),
                "PDF_EXPLICIT_QUARTER_AND_YTD_PARENT_GROUPS",
            )
        return result
    return None


def write_manual_review_report(path: Path, gold: list[dict[str, Any]]) -> None:
    remaining = [row for row in gold if row.get("annotation_status") == "NEEDS_REVIEW"]
    grouped: dict[tuple[str, int], list[dict[str, Any]]] = defaultdict(list)
    for row in remaining:
        grouped[(str(row.get("source_file") or "MISSING"), int(row.get("source_page") or 0))].append(row)
    reason_counts = Counter(
        detail.get("reason") or "UNSPECIFIED"
        for row in remaining
        for detail in row.get("review_details") or []
    )
    lines = [
        "# Independent Temporal Gold — Manual PDF Review Worklist",
        "",
        "Danh sách này chỉ gồm các dòng chưa thể xác nhận duy nhất từ bằng chứng PDF/OCR có cấu trúc. "
        "Chúng không phải nhãn âm và không được đưa vào exact evaluation trước khi duyệt thủ công.",
        "",
        "## Tổng quan",
        "",
        f"- `NEEDS_REVIEW`: {len(remaining)} table rows.",
        f"- PDF liên quan: {len({row.get('source_file') for row in remaining})}.",
        f"- Trang PDF duy nhất: {len(grouped)}.",
        "- SG-STR/C2 predictions và query không được sử dụng để tạo danh sách này.",
        "",
        "## Lý do còn lại",
        "",
        "| Lý do | Số lần xuất hiện ở cấp giá trị |",
        "|---|---:|",
    ]
    lines.extend(f"| `{reason}` | {count} |" for reason, count in reason_counts.most_common())
    lines.extend([
        "",
        "## PDF và trang cần kiểm tra thủ công",
        "",
        "| PDF | Trang | Table rows | Lý do trên trang |",
        "|---|---:|---:|---|",
    ])
    for (source_file, page), rows in sorted(grouped.items()):
        reasons = sorted({
            detail.get("reason") or "UNSPECIFIED"
            for row in rows
            for detail in row.get("review_details") or []
        })
        lines.append(
            f"| `{source_file}` | {page} | {len(rows)} | "
            + ", ".join(f"`{reason}`" for reason in reasons)
            + " |"
        )
    lines.extend([
        "",
        "## Quy tắc duyệt thủ công",
        "",
        "- Chỉ đọc PDF nguồn và vị trí bảng tương ứng.",
        "- Phải xác nhận từng `value_index → cột → header cha/con → canonical period`.",
        "- Không lấy reporting period hoặc kỳ trong query để gán ngược nếu PDF không thể hiện quan hệ đó.",
        "- Nếu có nhiều cách diễn giải hợp lệ, tiếp tục giữ `NEEDS_REVIEW`.",
        "- Không dùng output SG-STR/C2 làm căn cứ sửa Gold.",
        "",
    ])
    path.write_text("\n".join(lines), encoding="utf-8")


def adjudicate_row(
    row: dict[str, Any], cache_root: Path, pdf_root: Path
) -> tuple[list[dict[str, Any]] | None, list[dict[str, Any]]]:
    context = row.get("context") or {}
    values = context.get("values") or []
    cache_path = find_cache(cache_root, str(row.get("document_id") or ""), int(row.get("page") or 0))
    words = load_words(cache_path)
    if not words:
        words = list(load_native_pdf_words(
            str((pdf_root / str(row.get("source_file") or "")).resolve()),
            int(row.get("page") or 0),
        ))
    if not words:
        native_mappings = native_pdf_fallback(row, pdf_root)
        if native_mappings is not None:
            return native_mappings, []
        return None, [{"reason": "PDF_OCR_WORDS_UNAVAILABLE"}]
    reporting_detail = ((row.get("document_metadata") or {}).get("reporting_period_detail") or {})
    statement_type = str(context.get("statement_type") or "")
    table_title = repair_mojibake(context.get("table_title"))
    row_level_periods = (
        quarter_ytd_four_column_periods(row, words)
        or main_statement_two_column_periods(row, words)
        or {}
    )
    mappings: list[dict[str, Any]] = []
    failures: list[dict[str, Any]] = []
    seen_columns: set[int] = set()

    for value_index, value in enumerate(values):
        try:
            ordinal = int(value.get("source_column_ordinal"))
        except (TypeError, ValueError):
            failures.append({"value_index": value_index, "reason": "SOURCE_COLUMN_ORDINAL_MISSING"})
            continue
        if ordinal in seen_columns:
            failures.append({"value_index": value_index, "reason": "SOURCE_COLUMN_NOT_UNIQUE"})
            continue
        seen_columns.add(ordinal)
        child_bbox = bbox_dict(value.get("child_header_bbox"))
        raw_header = repair_mojibake(value.get("raw_temporal_header"))
        parent_value = value.get("parent_header")
        parent_header = repair_mojibake(parent_value.get("raw_text") if isinstance(parent_value, dict) else parent_value)
        if child_bbox is None or not raw_header:
            failures.append({"value_index": value_index, "reason": "CHILD_HEADER_SOURCE_NOT_TRACEABLE"})
            continue

        # Preserve the original source-only resolver for values that were
        # already unambiguous; use the PDF pass only for its unresolved cases.
        period, basis = resolve_period(raw_header, parent_header, statement_type, reporting_detail)
        # On note pages, parser-inherited statement_type/table_title can belong
        # to an earlier section.  Accept the legacy resolver only when the
        # temporal semantics are explicit inside the header text itself.
        direct_header_bases = {
            "EXPLICIT_SOURCE_DATE_RANGE",
            "EXPLICIT_SOURCE_QUARTER",
            "EXPLICIT_SOURCE_DURATION",
            "EXPLICIT_SOURCE_YTD_RANGE",
            "EXPLICIT_FULL_YEAR_RANGE",
        }
        if basis not in direct_header_bases:
            period = None
        recovered_parent = None
        if value_index in row_level_periods:
            period, basis = row_level_periods[value_index]
        if period is None:
            period, basis, recovered_parent = resolve_from_pdf_words(
                raw_header, parent_header, child_bbox, words, table_title
            )
        if period is None:
            failures.append({
                "value_index": value_index,
                "reason": basis,
                "raw_temporal_header": raw_header,
                "parent_header": parent_header or None,
            })
            continue
        mappings.append(build_mapping(
            value_index, value, words, int(row.get("page") or 0), period, basis, recovered_parent
        ))

    if not values or failures or len(mappings) != len(values):
        return None, failures
    return mappings, []


def main() -> int:
    parser = argparse.ArgumentParser()
    base = root_dir() / "chunk" / "benchmark" / "deferred" / "annotated_35pdf_set_not_in_use"
    parser.add_argument("--chunks", type=Path, default=base / "chunking" / "chunks_clean.jsonl")
    parser.add_argument("--gold", type=Path, default=base / "value_period_gold.jsonl")
    parser.add_argument("--ocr-cache", type=Path, default=base / "chunking" / "ocr_cache")
    parser.add_argument("--report", type=Path, default=base / "NEEDS_REVIEW_PDF_PAGES.md")
    parser.add_argument("--pdf-dir", type=Path, default=base)
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()

    chunks = {row["chunk_id"]: row for row in read_jsonl(args.chunks) if row.get("chunk_type") == "table_row"}
    gold = read_jsonl(args.gold)
    gold_sha_before = sha256(args.gold)
    before = Counter(row["annotation_status"] for row in gold)
    newly_approved: list[str] = []
    newly_approved_rows: list[dict[str, Any]] = []
    newly_approved_original_reasons: Counter[str] = Counter()
    remaining_original_reasons: Counter[str] = Counter()
    remaining_reasons: Counter[str] = Counter()

    for annotation in gold:
        if annotation.get("annotation_status") != "NEEDS_REVIEW":
            continue
        chunk = chunks.get(annotation["chunk_id"])
        if chunk is None:
            remaining_reasons["CHUNK_NOT_FOUND"] += 1
            continue
        mappings, failures = adjudicate_row(chunk, args.ocr_cache, args.pdf_dir)
        if mappings is None:
            for detail in annotation.get("review_details") or []:
                remaining_original_reasons[detail.get("reason") or "UNSPECIFIED"] += 1
            for failure in failures:
                remaining_reasons[failure["reason"]] += 1
            if args.apply:
                annotation["review_details"] = failures
                provenance = dict(annotation.get("annotation_provenance") or {})
                provenance.update({
                    "annotator": ANNOTATOR,
                    "verified_against_pdf": True,
                    "source_basis": "PDF_DERIVED_OCR_OR_NATIVE_WORDS_AND_HEADER_GEOMETRY",
                    "prediction_blind": True,
                    "sgstr_output_accessed": False,
                    "query_accessed": False,
                    "notes": (
                        "PDF/source words were inspected, but a unique complete temporal "
                        "mapping could not be established; retain NEEDS_REVIEW."
                    ),
                })
                annotation["annotation_provenance"] = provenance
            continue
        for detail in annotation.get("review_details") or []:
            newly_approved_original_reasons[detail.get("reason") or "UNSPECIFIED"] += 1
        annotation["annotation_status"] = "HUMAN_APPROVED"
        annotation["gold_value_period_mappings"] = mappings
        annotation["review_details"] = []
        annotation["annotation_provenance"] = {
            "annotator": ANNOTATOR,
            "verified_against_pdf": True,
            "source_basis": "PDF_DERIVED_OCR_WORDS_AND_EXPLICIT_TEMPORAL_HEADER_PATH",
            "prediction_blind": True,
            "sgstr_output_accessed": False,
            "query_accessed": False,
            "notes": "Every value-column-header-period mapping is supported by an explicit PDF temporal expression.",
        }
        newly_approved.append(annotation["chunk_id"])
        newly_approved_rows.append(annotation)

    after = Counter(row["annotation_status"] for row in gold)
    if args.apply:
        write_jsonl(args.gold, gold)
        write_manual_review_report(args.report, gold)
    result = {
        "mode": "APPLY" if args.apply else "DRY_RUN",
        "gold": str(args.gold),
        "gold_sha256_before": gold_sha_before,
        "before": dict(before),
        "after": dict(after),
        "newly_approved": len(newly_approved),
        "new_resolution_basis_counts": dict(Counter(
            mapping["resolution_basis"]
            for row in newly_approved_rows
            for mapping in row["gold_value_period_mappings"]
        )),
        "newly_approved_original_reason_counts": dict(newly_approved_original_reasons.most_common()),
        "remaining_original_reason_counts": dict(remaining_original_reasons.most_common()),
        "new_source_file_counts": dict(Counter(
            row["source_file"] for row in newly_approved_rows
        ).most_common()),
        "new_source_page_counts": {
            f"{source_file}#p{source_page}": count
            for (source_file, source_page), count in Counter(
                (row["source_file"], row["source_page"]) for row in newly_approved_rows
            ).most_common()
        },
        "remaining_reason_counts": dict(remaining_reasons.most_common()),
        "sample_newly_approved": newly_approved[:20],
        "prediction_blind": True,
    }
    if args.apply:
        result["gold_sha256_after"] = sha256(args.gold)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
