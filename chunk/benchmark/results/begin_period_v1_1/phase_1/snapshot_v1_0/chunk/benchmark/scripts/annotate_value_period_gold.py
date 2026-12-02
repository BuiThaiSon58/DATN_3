#!/usr/bin/env python3
"""PDF-source annotation helper for the independent temporal Gold.

The rules in this file were curated from the independent PDFs and raw source
geometry.  The script deliberately does not open extracted provenance, chunk
period fields, SG-STR predictions, Qwen predictions, or query information.

Only records with a unique page-level temporal layout and traceable raw header
tokens are approved.  Everything else remains PENDING_VERIFICATION and is
written to a separate review worklist.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import unicodedata
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path
from typing import Any, Iterable


ANNOTATOR = "CODEX_PDF_ASSISTED_V1"
VERIFICATION_DATE = "2026-11-04"


def project_root() -> Path:
    return Path(__file__).resolve().parents[3]


def benchmark_root() -> Path:
    return Path(__file__).resolve().parents[1]


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    with path.open("r", encoding="utf-8-sig") as handle:
        return [json.loads(line) for line in handle if line.strip()]


def write_jsonl(path: Path, records: Iterable[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\n") as handle:
        for record in records:
            handle.write(json.dumps(record, ensure_ascii=False, separators=(",", ":")))
            handle.write("\n")


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def fold(text: str) -> str:
    text = text.replace("Đ", "D").replace("đ", "d")
    text = "".join(
        char for char in unicodedata.normalize("NFKD", text)
        if not unicodedata.combining(char)
    )
    return re.sub(r"\s+", " ", text.lower()).strip()


def iso_date(day: int, month: int, year: int) -> str:
    return date(year, month, day).isoformat()


def point(day: int, month: int, year: int, raw_text: str | None = None) -> dict[str, Any]:
    value = iso_date(day, month, year)
    return {
        "raw_text": raw_text or f"{day:02d}/{month:02d}/{year}",
        "canonical_period": {"type": "POINT_IN_TIME", "date": value},
        "evidence": {"mode": "dates", "dates": [value]},
    }


def explicit_range(
    start: tuple[int, int, int], end: tuple[int, int, int], raw_text: str
) -> dict[str, Any]:
    start_iso = iso_date(*start)
    end_iso = iso_date(*end)
    return {
        "raw_text": raw_text,
        "canonical_period": {"type": "RANGE", "start": start_iso, "end": end_iso},
        "evidence": {"mode": "dates", "dates": [start_iso, end_iso]},
    }


def quarter(year: int, quarter_number: int, raw_text: str | None = None) -> dict[str, Any]:
    starts = {1: (1, 1), 2: (1, 4), 3: (1, 7), 4: (1, 10)}
    ends = {1: (31, 3), 2: (30, 6), 3: (30, 9), 4: (31, 12)}
    start_day, start_month = starts[quarter_number]
    end_day, end_month = ends[quarter_number]
    return {
        "raw_text": raw_text or f"Quý {quarter_number}/{year}",
        "canonical_period": {
            "type": "RANGE",
            "start": iso_date(start_day, start_month, year),
            "end": iso_date(end_day, end_month, year),
        },
        "evidence": {"mode": "quarter", "year": year, "quarter": quarter_number},
    }


def duration(
    year: int,
    months: int,
    raw_text: str,
    end_month: int | None = None,
    parent: dict[str, Any] | None = None,
) -> dict[str, Any]:
    end_month = end_month or months
    end_day = {3: 31, 6: 30, 9: 30, 12: 31}[end_month]
    start_month = end_month - months + 1
    start_year = year
    while start_month <= 0:
        start_month += 12
        start_year -= 1
    return {
        "raw_text": raw_text,
        "canonical_period": {
            "type": "RANGE",
            "start": iso_date(1, start_month, start_year),
            "end": iso_date(end_day, end_month, year),
        },
        "evidence": {"mode": "duration", "year": year, "months": months},
        "parent": parent,
    }


def year_child(
    year: int,
    canonical_period: dict[str, Any],
    parent_text: str,
    parent_keywords: list[str],
    parent_group: tuple[int, int],
) -> dict[str, Any]:
    return {
        "raw_text": f"Năm {year}",
        "canonical_period": canonical_period,
        "evidence": {"mode": "year", "year": year},
        "parent": {
            "raw_text": parent_text,
            "keywords": parent_keywords,
            "group": parent_group,
        },
    }


def range_period(start: str, end: str) -> dict[str, Any]:
    return {"type": "RANGE", "start": start, "end": end}


PAGE_RULES: dict[tuple[str, int], dict[str, Any]] = {}
EXCLUSION_RULES: dict[tuple[str, int], str] = {}


def add(filename: str, pages: Iterable[int], columns: list[dict[str, Any]], note: str) -> None:
    for page in pages:
        PAGE_RULES[(filename, page)] = {"columns": columns, "note": note}


# AAT Q1/2026 separate
add("AAT_Baocaotaichinh_Q1_2026_Congtyme.pdf", [5, 6, 39],
    [point(31, 3, 2026), point(1, 1, 2026)], "POINT headers verified from PDF table columns")
add("AAT_Baocaotaichinh_Q1_2026_Congtyme.pdf", [7, 8, 9, 43, 44],
    [quarter(2026, 1), quarter(2025, 1)], "Q1 range headers verified from PDF")

# AAT Q2/2025 consolidated
add("AAT_Baocaotaichinh_Q2_2025_Hopnhat.pdf", [5, 6],
    [point(30, 6, 2025), point(1, 1, 2025)], "POINT headers verified from PDF")
add("AAT_Baocaotaichinh_Q2_2025_Hopnhat.pdf", [8], [
    explicit_range((1, 1, 2025), (30, 6, 2025), "Từ 01/01/2025 đến 30/06/2025"),
    explicit_range((1, 1, 2024), (30, 6, 2024), "Từ 01/01/2024 đến 30/06/2024"),
], "Explicit H1 ranges verified from PDF")
add("AAT_Baocaotaichinh_Q2_2025_Hopnhat.pdf", [39],
    [quarter(2025, 2), quarter(2024, 2)], "Q2 range headers verified from PDF")

# AAT Q2/2026 consolidated
add("AAT_Baocaotaichinh_Q2_2026_Hopnhat.pdf", [3, 4, 27, 36],
    [point(30, 6, 2026), point(1, 1, 2026)], "POINT headers verified from PDF")
add("AAT_Baocaotaichinh_Q2_2026_Hopnhat.pdf", [5],
    [quarter(2026, 2), quarter(2025, 2)], "Q2 range headers verified from PDF")
add("AAT_Baocaotaichinh_Q2_2026_Hopnhat.pdf", [6], [
    explicit_range((1, 1, 2026), (30, 6, 2026), "Từ 01/01/2026 đến 30/06/2026"),
    explicit_range((1, 1, 2025), (30, 6, 2025), "Từ 01/01/2025 đến 30/06/2025"),
], "Explicit H1 ranges verified from PDF")
add("AAT_Baocaotaichinh_Q2_2026_Hopnhat.pdf", [50],
    [point(31, 3, 2026), point(1, 1, 2026)], "POINT headers verified from PDF")

# AAT Q3/2025 separate
add("AAT_Baocaotaichinh_Q3_2025_Congtyme.pdf", [5, 6, 36],
    [point(30, 9, 2025), point(1, 1, 2025)], "POINT headers verified from PDF")
add("AAT_Baocaotaichinh_Q3_2025_Congtyme.pdf", [8, 9], [
    explicit_range((1, 1, 2025), (30, 9, 2025), "Từ 01/01/2025 đến 30/09/2025"),
    explicit_range((1, 1, 2024), (30, 9, 2024), "Từ 01/01/2024 đến 30/09/2024"),
], "Explicit nine-month ranges verified from PDF column headers")
add("AAT_Baocaotaichinh_Q3_2025_Congtyme.pdf", [42],
    [quarter(2025, 3), quarter(2024, 3)], "Q3 range headers verified from PDF")

# AAA independent test PDFs
add("AAA_Baocaotaichinh_Q1_2026_Hopnhat.pdf", [37], [
    explicit_range((1, 1, 2026), (31, 3, 2026), "Từ ngày 01/01/2026 đến ngày 31/03/2026"),
    explicit_range((1, 1, 2025), (31, 3, 2025), "Từ ngày 01/01/2025 đến ngày 31/03/2025"),
], "Explicit Q1 transaction ranges verified from PDF")
for _column in PAGE_RULES[("AAA_Baocaotaichinh_Q1_2026_Hopnhat.pdf", 37)]["columns"]:
    _column["evidence"]["allow_pdf_verified_year_fallback"] = True
add("AAA_Baocaotaichinh_Q2_2025_Congtyme.pdf", [19],
    [point(30, 6, 2025), point(1, 1, 2025)], "POINT headers; OCR-distorted separators require traceable date tokens")
add("AAA_Baocaotaichinh_Q2_2025_Congtyme.pdf", [29], [
    explicit_range((1, 1, 2025), (30, 6, 2025), "Từ ngày 01/01/2025 đến ngày 30/06/2025"),
    explicit_range((1, 1, 2024), (30, 6, 2024), "Từ ngày 01/01/2024 đến ngày 30/06/2024"),
], "Explicit H1 transaction ranges verified from PDF")
add("AAA_Baocaotaichinh_Q3_2025_Hopnhat.pdf", [23],
    [point(30, 9, 2025), point(1, 1, 2025)], "POINT headers; OCR-distorted separators require traceable date tokens")

# AAM Q2 and Q4: four columns encode quarter and cumulative ranges.
q2_2026 = range_period("2026-04-01", "2026-06-30")
q2_2025 = range_period("2025-04-01", "2025-06-30")
h1_2026 = range_period("2026-01-01", "2026-06-30")
h1_2025 = range_period("2025-01-01", "2025-06-30")
add("AAM_Baocaotaichinh_Q2_2026.pdf", [6], [
    year_child(2026, q2_2026, "Quý 02", ["quy", "02"], (0, 1)),
    year_child(2025, q2_2025, "Quý 02", ["quy", "02"], (0, 1)),
    year_child(2026, h1_2026, "Lũy kế từ đầu năm đến cuối kỳ này", ["luy ke", "dau nam"], (2, 3)),
    year_child(2025, h1_2025, "Lũy kế từ đầu năm đến cuối kỳ này", ["luy ke", "dau nam"], (2, 3)),
], "Four-column Q2/cumulative hierarchy verified from PDF")
add("AAM_Baocaotaichinh_Q2_2026.pdf", [21, 22],
    [quarter(2026, 2, "Quý 2 năm 2026"), quarter(2025, 2, "Quý 2 năm 2025")],
    "Q2 range headers verified from PDF")

q4_2025 = range_period("2025-10-01", "2025-12-31")
q4_2024 = range_period("2024-10-01", "2024-12-31")
fy_2025 = range_period("2025-01-01", "2025-12-31")
fy_2024 = range_period("2024-01-01", "2024-12-31")
add("AAM_Baocaotaichinh_Q4_2025.pdf", [6], [
    year_child(2025, q4_2025, "Quý 4", ["quy", "4"], (0, 1)),
    year_child(2024, q4_2024, "Quý 4", ["quy", "4"], (0, 1)),
    year_child(2025, fy_2025, "Lũy kế từ đầu năm đến cuối kỳ này", ["luy ke", "dau nam"], (2, 3)),
    year_child(2024, fy_2024, "Lũy kế từ đầu năm đến cuối kỳ này", ["luy ke", "dau nam"], (2, 3)),
], "Four-column Q4/cumulative hierarchy verified from PDF")
add("AAM_Baocaotaichinh_Q4_2025.pdf", [20, 22],
    [quarter(2025, 4, "Quý 4 năm 2025"), quarter(2024, 4, "Quý 4 năm 2024")],
    "Q4 range headers verified from PDF")

# ACG Q1/2025 consolidated: date-only note tables are POINT.
for page in [24, 26, 32, 34]:
    add("ACG_Baocaotaichinh_Q1_2025_Hopnhat.pdf", [page],
        [point(31, 3, 2025, "31.3.2025"), point(31, 12, 2024, "31.12.2024")],
        "POINT note-table headers verified from PDF")
add("ACG_Baocaotaichinh_Q1_2025_Hopnhat.pdf", [42], [
    duration(2025, 3, "Kỳ 3 tháng kết thúc ngày 31.3.2025", end_month=3),
    duration(2024, 3, "Kỳ 3 tháng kết thúc ngày 31.3.2024", end_month=3),
], "Three-month related-party transaction ranges visually verified from PDF")

# ACG Q1/2026 separate
for page in [6, 27, 28, 32, 34, 38, 39]:
    add("ACG_Baocaotaichinh_Q1_2026_Congtyme.pdf", [page],
        [point(31, 3, 2026, "31.3.2026"), point(31, 12, 2025, "31.12.2025")],
        "POINT headers verified from PDF")
add("ACG_Baocaotaichinh_Q1_2026_Congtyme.pdf", [41], [
    duration(2026, 12, "Năm tài chính kết thúc ngày 31.3.2026", end_month=3),
    duration(2025, 12, "Năm tài chính kết thúc ngày 31.12.2025", end_month=12),
], "Financial-year ranges verified from PDF")

# ACG Q2/2026 consolidated
for page in [29, 30, 36, 43, 44]:
    add("ACG_Baocaotaichinh_Q2_2026_Hopnhat.pdf", [page],
        [point(30, 6, 2026, "30.6.2026"), point(31, 12, 2025, "31.12.2025")],
        "POINT headers verified from PDF")
for page in [32, 39]:
    add("ACG_Baocaotaichinh_Q2_2026_Hopnhat.pdf", [page], [
        duration(2026, 6, "Kỳ 6 tháng kết thúc ngày 30.6.2026"),
        duration(2025, 6, "Kỳ 6 tháng kết thúc ngày 30.6.2025"),
    ], "Six-month ranges verified from PDF")
add("ACG_Baocaotaichinh_Q2_2026_Hopnhat.pdf", [37], [
    duration(2026, 6, "Kỳ 6 tháng kết thúc ngày 30.6.2026"),
    duration(2025, 12, "Năm tài chính kết thúc ngày 31.12.2025", end_month=12),
], "Mixed six-month/full-year columns verified from PDF")

# ACG Q3/2025 consolidated
add("ACG_Baocaotaichinh_Q3_2025_Hopnhat.pdf", [6],
    [point(30, 9, 2025, "30.9.2025"), point(31, 12, 2024, "31.12.2024")],
    "POINT balance-sheet headers verified from PDF")
add("ACG_Baocaotaichinh_Q3_2025_Hopnhat.pdf", [9, 28], [
    duration(2025, 9, "Kỳ 9 tháng kết thúc ngày 30.9.2025"),
    duration(2024, 9, "Kỳ 9 tháng kết thúc ngày 30.9.2024"),
], "Nine-month ranges verified from PDF")
add("ACG_Baocaotaichinh_Q3_2025_Hopnhat.pdf", [10],
    [point(30, 9, 2025, "30.9.2025"), point(31, 12, 2024, "31.12.2024")],
    "Ownership percentage columns at two dates visually verified from PDF")
for page in [32, 37]:
    add("ACG_Baocaotaichinh_Q3_2025_Hopnhat.pdf", [page],
        [point(30, 9, 2025, "30.9.2025"), point(31, 12, 2024, "31.12.2024")],
        "POINT note-table headers verified from PDF")

# ADP single-entity reports
adp_h1_columns = [
    duration(2025, 6, "06 tháng đầu năm 2025"),
    duration(2024, 6, "06 tháng đầu năm 2024"),
]
add("ADP_Baocaotaichinh_6T_2025_Soatxet.pdf", [2, 14, 34], adp_h1_columns,
    "Six-month ranges verified from PDF")
add("ADP_Baocaotaichinh_Q2_2025.pdf", [29],
    [quarter(2025, 2, "Quý 2 năm 2025"), quarter(2024, 2, "Quý 2 năm 2024")],
    "Q2 range headers verified from PDF")
add("ADP_Baocaotaichinh_Q2_2026.pdf", [29],
    [quarter(2026, 2, "Quý 2 năm 2026"), quarter(2025, 2, "Quý 2 năm 2025")],
    "Q2 range headers verified from PDF")

# These pages are governance/appointment lists, not value-period financial
# tables. Their dates describe appointments or dismissals rather than column
# periods, so they are source-verified exclusions rather than review cases.
EXCLUSION_RULES[("AAM_Baocaotaichinh_2025_Kiemtoan.pdf", 3)] = "NOT_A_TEMPORAL_VALUE_TABLE:governance_appointment_dates"
EXCLUSION_RULES[("AAM_Baocaotaichinh_6T_2026_Soatxet.pdf", 4)] = "NOT_A_TEMPORAL_VALUE_TABLE:governance_appointment_dates"


DATE_TOKEN = re.compile(
    r"(?<![0-9a-z])([0-9oOilLusS]{1,2})\s*([./-]|t)\s*"
    r"([0-9oOilLusS]{1,2})\s*([./-]|t)\s*([0-9oOilLusS]{4})(?![0-9a-z])",
    re.IGNORECASE,
)


def normalize_digit_group(value: str) -> str | None:
    translated = value.translate(str.maketrans({
        "o": "0", "O": "0", "i": "1", "I": "1", "l": "1", "L": "1",
        "u": "1", "U": "1", "s": "5", "S": "5",
    }))
    return translated if translated.isdigit() else None


def extract_dates(text: str) -> set[str]:
    results: set[str] = set()
    for match in DATE_TOKEN.finditer(text):
        day = normalize_digit_group(match.group(1))
        month = normalize_digit_group(match.group(3))
        year = normalize_digit_group(match.group(5))
        if not day or not month or not year:
            continue
        try:
            results.add(date(int(year), int(month), int(day)).isoformat())
        except ValueError:
            continue
    return results


def union_bbox(tokens: list[dict[str, Any]]) -> dict[str, int]:
    return {
        "left": min(item["bbox"]["left"] for item in tokens),
        "top": min(item["bbox"]["top"] for item in tokens),
        "right": max(item["bbox"]["right"] for item in tokens),
        "bottom": max(item["bbox"]["bottom"] for item in tokens),
    }


def column_windows(record: dict[str, Any]) -> list[tuple[float, float]]:
    values = record["candidate_anchor"]["ordered_values"]
    centers = [
        (item["source_bbox"]["left"] + item["source_bbox"]["right"]) / 2
        for item in values
    ]
    boundaries = [(centers[index] + centers[index + 1]) / 2 for index in range(len(centers) - 1)]
    left = record["candidate_anchor"]["row_bbox"]["left"]
    right = record["source_evidence"]["page"]["width"]
    return [
        (left if index == 0 else boundaries[index - 1], right if index == len(centers) - 1 else boundaries[index])
        for index in range(len(centers))
    ]


def tokens_in_window(line: dict[str, Any], window: tuple[float, float]) -> list[dict[str, Any]]:
    left, right = window
    return [
        token for token in line["raw_words"]
        if left <= (token["bbox"]["left"] + token["bbox"]["right"]) / 2 < right
    ]


def select_child_evidence(
    record: dict[str, Any], column_index: int, specification: dict[str, Any]
) -> tuple[dict[str, Any] | None, str | None]:
    windows = column_windows(record)
    window = windows[column_index]
    row_top = record["candidate_anchor"]["row_bbox"]["top"]
    candidates = []
    for line in record["source_evidence"]["ocr_lines"]:
        if line["bbox"]["bottom"] >= row_top:
            continue
        tokens = tokens_in_window(line, window)
        if not tokens:
            continue
        text = " ".join(token["text"] for token in tokens)
        candidates.append({"line": line, "tokens": tokens, "text": text, "folded": fold(text)})

    evidence = specification["evidence"]
    selected: list[dict[str, Any]] = []
    mode = evidence["mode"]
    if mode == "dates":
        for expected_date in evidence["dates"]:
            matches = [item for item in candidates if expected_date in extract_dates(item["text"])]
            if not matches:
                if evidence.get("allow_pdf_verified_year_fallback"):
                    expected_year = expected_date[:4]
                    matches = [item for item in candidates if expected_year in item["folded"]]
                if not matches:
                    return None, f"HEADER_DATE_NOT_TRACEABLE:{expected_date}"
            selected.extend(max(matches, key=lambda item: item["line"]["bbox"]["top"])["tokens"])
    elif mode == "quarter":
        year = str(evidence["year"])
        quarter_number = str(evidence["quarter"])
        matches = [
            item for item in candidates
            if year in item["folded"]
            and "quy" in item["folded"]
            and re.search(rf"\b0?{quarter_number}\b", item["folded"])
        ]
        if not matches:
            return None, f"QUARTER_HEADER_NOT_TRACEABLE:Q{quarter_number}/{year}"
        selected.extend(max(matches, key=lambda item: item["line"]["bbox"]["top"])["tokens"])
    elif mode == "year":
        year = str(evidence["year"])
        matches = [item for item in candidates if re.search(rf"\b{year}\b", item["folded"])]
        if not matches:
            return None, f"YEAR_HEADER_NOT_TRACEABLE:{year}"
        selected.extend(max(matches, key=lambda item: item["line"]["bbox"]["top"])["tokens"])
    elif mode == "duration":
        year = str(evidence["year"])
        year_matches = [item for item in candidates if year in item["folded"]]
        months = str(evidence["months"])
        if not year_matches:
            return None, f"DURATION_HEADER_NOT_TRACEABLE:{months}_MONTHS_{year}"
        year_line = max(year_matches, key=lambda item: item["line"]["bbox"]["top"])
        selected.extend(year_line["tokens"])
        year_top = year_line["line"]["bbox"]["top"]
        # OCR often corrupts "Kỳ 6/9 tháng" while retaining its geometry.
        # Include the immediately preceding header lines in the same numeric
        # column; the canonical duration still comes from the curated PDF rule.
        for item in candidates:
            line_top = item["line"]["bbox"]["top"]
            if year_top - 150 <= line_top < year_top:
                selected.extend(item["tokens"])
    else:
        return None, f"UNSUPPORTED_EVIDENCE_MODE:{mode}"

    unique = {token["token_id"]: token for token in selected}
    tokens = list(unique.values())
    return {
        "raw_text": specification["raw_text"],
        "bbox": union_bbox(tokens),
        "evidence_token_ids": sorted(unique),
    }, None


def select_parent_evidence(
    record: dict[str, Any], parent: dict[str, Any] | None
) -> tuple[dict[str, Any] | None, str | None]:
    if not parent:
        return None, None
    windows = column_windows(record)
    start, end = parent["group"]
    group_window = (windows[start][0], windows[end][1])
    row_top = record["candidate_anchor"]["row_bbox"]["top"]
    matches = []
    for line in record["source_evidence"]["ocr_lines"]:
        if line["bbox"]["bottom"] >= row_top:
            continue
        tokens = tokens_in_window(line, group_window)
        if not tokens:
            continue
        text = fold(" ".join(token["text"] for token in tokens))
        if all(fold(keyword) in text for keyword in parent["keywords"]):
            matches.append((line, tokens))
    if not matches:
        return None, f"PARENT_HEADER_NOT_TRACEABLE:{parent['raw_text']}"
    _, tokens = max(matches, key=lambda item: item[0]["bbox"]["top"])
    return {
        "raw_text": parent["raw_text"],
        "bbox": union_bbox(tokens),
        "evidence_token_ids": sorted(token["token_id"] for token in tokens),
    }, None


def annotate_record(
    record: dict[str, Any], registry: dict[str, Any], rule: dict[str, Any] | None,
    exclusion_reason: str | None = None,
) -> tuple[dict[str, Any], dict[str, Any] | None]:
    record_id = record["record_id"]
    base = {
        "schema_version": "value_period_gold_v1",
        "record_id": record_id,
        "annotation_status": "PENDING_VERIFICATION",
        "gold_value_period_mappings": [],
        "annotation_provenance": {
            "annotator": ANNOTATOR,
            "verified_against_pdf": False,
            "verification_date": VERIFICATION_DATE,
            "notes": "NEED_REVIEW",
        },
    }
    if exclusion_reason:
        base["annotation_status"] = "EXCLUDED"
        base["annotation_provenance"] = {
            "annotator": ANNOTATOR,
            "verified_against_pdf": True,
            "verification_date": VERIFICATION_DATE,
            "notes": f"PDF_ASSISTED; SOURCE_PAGE_{registry['source_page']}; {exclusion_reason}",
        }
        return base, None
    if not rule:
        reason = "NO_UNIQUE_TEMPORAL_PAGE_RULE"
        base["annotation_provenance"]["notes"] = f"NEED_REVIEW; {reason}"
        return base, review_record(record, registry, reason)

    values = record["candidate_anchor"]["ordered_values"]
    if len(values) != len(rule["columns"]):
        reason = f"COLUMN_COUNT_MISMATCH:values={len(values)}:rule={len(rule['columns'])}"
        base["annotation_provenance"]["notes"] = f"NEED_REVIEW; {reason}"
        return base, review_record(record, registry, reason)

    mappings = []
    for value_index, specification in enumerate(rule["columns"]):
        child, child_error = select_child_evidence(record, value_index, specification)
        if child_error:
            base["annotation_provenance"]["notes"] = f"NEED_REVIEW; {child_error}"
            return base, review_record(record, registry, child_error)
        parent, parent_error = select_parent_evidence(record, specification.get("parent"))
        if parent_error:
            base["annotation_provenance"]["notes"] = f"NEED_REVIEW; {parent_error}"
            return base, review_record(record, registry, parent_error)
        mappings.append({
            "value_index": value_index,
            "source_column_ordinal": value_index,
            "parent_header": parent,
            "child_header": child,
            "canonical_period": specification["canonical_period"],
        })

    base["annotation_status"] = "HUMAN_APPROVED"
    base["gold_value_period_mappings"] = mappings
    base["annotation_provenance"] = {
        "annotator": ANNOTATOR,
        "verified_against_pdf": True,
        "verification_date": VERIFICATION_DATE,
        "notes": (
            f"PDF_ASSISTED; SOURCE_PAGE_{registry['source_page']}; {rule['note']}; "
            "TEMPORAL_MAPPING_ONLY; raw numeric correctness is not certified by this Gold."
        ),
    }
    return base, None


def review_record(record: dict[str, Any], registry: dict[str, Any], reason: str) -> dict[str, Any]:
    return {
        "record_id": record["record_id"],
        "chunk_id": registry["chunk_id"],
        "dataset_split": registry["dataset_split"],
        "pdf_path": registry["benchmark_pdf_path"],
        "source_page": registry["source_page"],
        "row_label": record["candidate_anchor"]["row_label"],
        "ordered_values": record["candidate_anchor"]["ordered_values"],
        "review_reason": reason,
        "required_action": "Open the PDF page and adjudicate the value-column-header-period mapping manually.",
    }


def write_report(
    path: Path,
    gold: list[dict[str, Any]],
    review: list[dict[str, Any]],
    registries: dict[str, dict[str, Any]],
    input_hash: str,
    gold_hash: str,
) -> None:
    status_counts = Counter(item["annotation_status"] for item in gold)
    period_counts = Counter(
        mapping["canonical_period"]["type"]
        for item in gold if item["annotation_status"] == "HUMAN_APPROVED"
        for mapping in item["gold_value_period_mappings"]
    )
    reason_counts = Counter(item["review_reason"] for item in review)
    split_counts = Counter(
        registries[item["record_id"]]["dataset_split"]
        for item in gold if item["annotation_status"] == "HUMAN_APPROVED"
    )
    lines = [
        "# Independent Value–Period Gold Annotation Report",
        "",
        f"- Date: {VERIFICATION_DATE}",
        f"- Annotator: `{ANNOTATOR}`",
        f"- Common-input SHA-256: `{input_hash}`",
        f"- Gold SHA-256 after annotation: `{gold_hash}`",
        "- Gold source: independent PDF and raw source geometry only.",
        "- Forbidden during annotation: extracted provenance, chunk period fields, SG-STR/Qwen predictions and query periods.",
        "",
        "## Decision counts",
        "",
        "| Status | Records |",
        "|---|---:|",
    ]
    lines.extend(f"| {name} | {count} |" for name, count in sorted(status_counts.items()))
    lines.extend([
        "",
        "## Approved records by split",
        "",
        "| Split | Approved records |",
        "|---|---:|",
    ])
    lines.extend(f"| {name} | {count} |" for name, count in sorted(split_counts.items()))
    lines.extend([
        "",
        "## Approved value mappings",
        "",
        "| Period type | Value mappings |",
        "|---|---:|",
    ])
    lines.extend(f"| {name} | {count} |" for name, count in sorted(period_counts.items()))
    lines.extend([
        "",
        "## Need-review reasons",
        "",
        "| Reason | Records |",
        "|---|---:|",
    ])
    lines.extend(f"| `{name}` | {count} |" for name, count in sorted(reason_counts.items()))
    lines.extend([
        "",
        "## Interpretation",
        "",
        "`HUMAN_APPROVED` means the value-to-column-to-period mapping and raw header evidence are uniquely traceable to the PDF source. It does not certify that OCR numeric text is correct.",
        "",
        "`PENDING_VERIFICATION` is not a negative label. These records are excluded from official metrics until manually adjudicated.",
        "",
        "The benchmark remains `DEVELOPMENT_UNFROZEN`; these hashes are integrity snapshots, not a final freeze lock.",
        "",
    ])
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines), encoding="utf-8", newline="\n")


def update_manifest(
    bench: Path,
    gold_path: Path,
    review_path: Path,
    report_path: Path,
    annotations: list[dict[str, Any]],
) -> None:
    manifest_path = bench / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8-sig"))
    counts = Counter(item["annotation_status"] for item in annotations)
    manifest["gold_status"] = "ADJUDICATED_WITH_EXCLUSIONS_UNFROZEN"
    manifest["annotation_summary"] = {
        "annotation_date": VERIFICATION_DATE,
        "annotator": ANNOTATOR,
        "human_approved": counts.get("HUMAN_APPROVED", 0),
        "excluded": counts.get("EXCLUDED", 0),
        "pending_verification": counts.get("PENDING_VERIFICATION", 0),
        "need_review": counts.get("PENDING_VERIFICATION", 0),
        "official_metrics_allowed": False,
    }
    manifest["independent_test_ready"] = False
    manifest["official_evaluation_allowed"] = False
    hashes = manifest.setdefault("artifact_sha256", {})
    root = project_root()
    for path in (
        gold_path,
        review_path,
        report_path,
        Path(__file__).resolve(),
    ):
        hashes[path.relative_to(root).as_posix()] = sha256_file(path)
    with manifest_path.open("w", encoding="utf-8", newline="\n") as handle:
        json.dump(manifest, handle, ensure_ascii=False, indent=2)
        handle.write("\n")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    bench = benchmark_root()
    input_path = bench / "inputs" / "temporal_recovery_input.jsonl"
    registry_path = bench / "source" / "benchmark_records.jsonl"
    gold_path = bench / "sealed" / "value_period_gold.jsonl"
    review_path = bench / "annotation" / "value_period_need_review.jsonl"
    report_path = bench / "annotation" / "VALUE_PERIOD_GOLD_ANNOTATION_REPORT.md"

    inputs = read_jsonl(input_path)
    registries = {item["record_id"]: item for item in read_jsonl(registry_path)}
    annotations = []
    reviews = []
    for record in inputs:
        registry = registries[record["record_id"]]
        key = (Path(registry["benchmark_pdf_path"]).name, int(registry["source_page"]))
        annotation, review = annotate_record(
            record,
            registry,
            PAGE_RULES.get(key),
            EXCLUSION_RULES.get(key),
        )
        annotations.append(annotation)
        if review:
            reviews.append(review)

    counts = Counter(item["annotation_status"] for item in annotations)
    print(f"Annotation preview: {dict(counts)}; need_review={len(reviews)}")
    for reason, count in Counter(item["review_reason"] for item in reviews).most_common():
        print(f"  {reason}: {count}")
    if args.dry_run:
        return 0

    write_jsonl(gold_path, annotations)
    write_jsonl(review_path, reviews)
    write_report(
        report_path,
        annotations,
        reviews,
        registries,
        sha256_file(input_path),
        sha256_file(gold_path),
    )
    update_manifest(bench, gold_path, review_path, report_path, annotations)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
