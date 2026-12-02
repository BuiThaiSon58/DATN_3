"""Extract only provenance constraints explicitly requested by a query."""

from __future__ import annotations

import re
from datetime import date
from typing import Any, Iterable

from src.parsing.date_role_classifier import fold_vietnamese


DATE_RE = re.compile(r"\b([0-3]?\d)\s*[/\-.]\s*([01]?\d)\s*[/\-.]\s*((?:19|20)\d{2})\b")
DATE_RANGE_RE = re.compile(
    r"\btu\s+ngay\s+([0-3]?\d)\s*[/\-.]\s*([01]?\d)\s*[/\-.]\s*((?:19|20)\d{2})"
    r"\s+(?:den|toi)\s+ngay\s+([0-3]?\d)\s*[/\-.]\s*([01]?\d)\s*[/\-.]\s*((?:19|20)\d{2})\b"
)
QUARTER_RE = re.compile(
    r"\b(?:q\s*([1-4])|quy\s*(i{1,3}|iv|[1-4]))\s*(?:[/\-]|nam\s*)?((?:19|20)\d{2})\b"
)
HALF_RE = re.compile(
    r"\b(?:(6)\s*thang\s*(dau|cuoi)\s*nam|h([12])\s*[/\-]?)\s*((?:19|20)\d{2})\b"
)
YEAR_RE = re.compile(r"\bnam\s*((?:19|20)\d{2})\b")


def _iso_date(day: str, month: str, year: str) -> str | None:
    try:
        return date(int(year), int(month), int(day)).isoformat()
    except ValueError:
        return None


def _quarter(year: int, quarter: int) -> dict[str, str]:
    start_month = 3 * (quarter - 1) + 1
    end_month = start_month + 2
    end_day = 30 if end_month in {6, 9} else 31
    return {
        "type": "RANGE",
        "label": f"{year}-Q{quarter}",
        "start": date(year, start_month, 1).isoformat(),
        "end": date(year, end_month, end_day).isoformat(),
    }


def _reporting_quarter(year: int, quarter: int) -> dict[str, str]:
    period = _quarter(year, quarter)
    period["type"] = "QUARTER"
    return period


def _half(year: int, half: int) -> dict[str, str]:
    return {
        "type": "RANGE",
        "label": f"{year}-H{half}",
        "start": date(year, 1 if half == 1 else 7, 1).isoformat(),
        "end": date(year, 6 if half == 1 else 12, 30 if half == 1 else 31).isoformat(),
    }


def _year(year: int) -> dict[str, str]:
    return {
        "type": "YEAR", "label": str(year),
        "start": date(year, 1, 1).isoformat(), "end": date(year, 12, 31).isoformat(),
    }


def _quarter_number(match: re.Match[str]) -> int:
    raw = match.group(1) or match.group(2)
    roman = {"i": 1, "ii": 2, "iii": 3, "iv": 4}
    return int(raw) if raw.isdigit() else roman[raw]


def _dedupe_periods(periods: list[dict[str, str]]) -> list[dict[str, str]]:
    output: list[dict[str, str]] = []
    seen: set[tuple[str | None, str | None]] = set()
    for period in periods:
        key = (period.get("type"), period.get("label"))
        if key not in seen:
            output.append(period)
            seen.add(key)
    return output


def extract_query_provenance(query: str, known_companies: Iterable[str] = ()) -> dict[str, Any]:
    """Parse explicit query constraints without consulting any candidate chunk."""
    folded = fold_vietnamese(query).casefold()
    upper_tokens = set(re.findall(r"\b[A-Z][A-Z0-9]{1,9}\b", query.upper()))
    company = next((value for value in sorted(set(known_companies)) if value.upper() in upper_tokens), None)

    quarter_matches = list(QUARTER_RE.finditer(folded))
    reporting_period = None
    if quarter_matches:
        match = quarter_matches[0]
        reporting_period = _reporting_quarter(int(match.group(3)), _quarter_number(match))
    else:
        year_matches = list(YEAR_RE.finditer(folded))
        if year_matches and re.search(r"\b(?:bctc|bao cao tai chinh)\b", folded):
            year = int(year_matches[0].group(1))
            reporting_period = {"type": "YEAR", "label": str(year),
                                "start": f"{year}-01-01", "end": f"{year}-12-31"}

    evidence_periods: list[dict[str, str]] = []
    occupied_dates: list[tuple[int, int]] = []
    for match in DATE_RANGE_RE.finditer(folded):
        start = _iso_date(match.group(1), match.group(2), match.group(3))
        end = _iso_date(match.group(4), match.group(5), match.group(6))
        if start and end and start <= end:
            evidence_periods.append({
                "type": "RANGE", "label": f"{start}/{end}", "start": start, "end": end,
            })
            occupied_dates.append(match.span())
    for match in DATE_RE.finditer(folded):
        if any(start <= match.start() < end for start, end in occupied_dates):
            continue
        iso = _iso_date(match.group(1), match.group(2), match.group(3))
        if iso:
            evidence_periods.append({"type": "POINT_IN_TIME", "label": iso, "date": iso})

    for match in HALF_RE.finditer(folded):
        if match.group(3):
            half = int(match.group(3))
        else:
            half = 1 if match.group(2) == "dau" else 2
        evidence_periods.append(_half(int(match.group(4)), half))

    if not evidence_periods and quarter_matches and not re.search(
        r"\b(?:bctc|bao cao tai chinh)\b.{0,30}\b(?:q|quy)\b", folded
    ):
        match = quarter_matches[0]
        evidence_periods.append(_quarter(int(match.group(3)), _quarter_number(match)))
    if not evidence_periods and reporting_period is None:
        year_matches = list(YEAR_RE.finditer(folded))
        if year_matches:
            evidence_periods.append(_year(int(year_matches[0].group(1))))

    scope = None
    if re.search(r"\b(?:hop nhat|consolidated)\b", folded):
        scope = "CONSOLIDATED"
    elif re.search(r"\b(?:rieng|cong ty me|separate)\b", folded):
        scope = "SEPARATE"

    statement_type = None
    if re.search(r"\bbao cao soat xet\b", folded):
        statement_type = "REVIEW_REPORT"
    elif re.search(r"\bbao cao cua ban (?:tong giam doc|giam doc|dieu hanh)\b", folded):
        statement_type = "MANAGEMENT_REPORT"
    elif re.search(r"\bmuc luc\b", folded):
        statement_type = "TABLE_OF_CONTENTS"
    elif re.search(r"\b(?:thong tin ve cong ty|thong tin doanh nghiep)\b", folded):
        statement_type = "CORPORATE_INFORMATION"
    elif re.search(r"\b(?:bang can doi|tinh hinh tai chinh|tai san|no phai tra)\b", folded):
        statement_type = "BALANCE_SHEET"
    elif re.search(r"\b(?:luu chuyen tien|dong tien)\b", folded):
        statement_type = "CASH_FLOW"
    elif re.search(r"\b(?:ket qua hoat dong|doanh thu|loi nhuan)\b", folded):
        statement_type = "INCOME_STATEMENT"
    elif re.search(r"\b(?:thuyet minh|chi phi|phai thu|phai tra|hang ton kho)\b", folded):
        statement_type = "NOTES"

    return {
        "company": company,
        "reporting_period": reporting_period,
        "evidence_periods": _dedupe_periods(evidence_periods),
        "scope": scope,
        "statement_type": statement_type,
    }
