"""Source-only temporal expression recognizer for the B1 baseline."""

from __future__ import annotations

import calendar
import re
import unicodedata
from dataclasses import dataclass
from datetime import date
from typing import Any

from src.parsing.evidence_period_parser import evidence_period_from_label
from src.utils.provenance_matching import period_key


DATE_RE = re.compile(
    r"(?<!\d)(0?[1-9]|[12]\d|3[01])\s*[/.-]\s*(0?[1-9]|1[0-2])\s*[/.-]\s*((?:19|20)\d{2})(?!\d)"
)
YEAR_RE = re.compile(r"(?<!\d)((?:19|20)\d{2})(?!\d)")
QUARTER_RE = re.compile(r"\b(?:quy|q)\s*(iv|iii|ii|i|[1-4])\b")
DURATION_RE = re.compile(r"\b(3|6|9|ba|sau|chin)\s*thang\b")


@dataclass(frozen=True)
class TemporalRecognition:
    status: str
    reason: str
    raw_text: str
    period: dict[str, Any] | None = None


def fold_text(value: str) -> str:
    normalized = unicodedata.normalize("NFD", value.casefold().replace("đ", "d"))
    without_marks = "".join(
        character for character in normalized
        if unicodedata.category(character) != "Mn"
    )
    return re.sub(r"[^a-z0-9]+", " ", without_marks).strip()


def _dates(text: str) -> list[date]:
    output: list[date] = []
    for match in DATE_RE.finditer(text):
        day, month, year = map(int, match.groups())
        try:
            parsed = date(year, month, day)
        except ValueError:
            continue
        if parsed not in output:
            output.append(parsed)
    folded = fold_text(text)
    word_pattern = re.compile(
        r"\bngay\s+(\d{1,2})\s+thang\s+(\d{1,2})\s+nam\s+((?:19|20)\d{2})\b"
    )
    for match in word_pattern.finditer(folded):
        day, month, year = map(int, match.groups())
        try:
            parsed = date(year, month, day)
        except ValueError:
            continue
        if parsed not in output:
            output.append(parsed)
    return output


def _quarter_number(raw: str) -> int | None:
    roman = {"i": 1, "ii": 2, "iii": 3, "iv": 4}
    return roman.get(raw, int(raw) if raw.isdigit() else None)


def _duration_months(raw: str) -> int | None:
    return {"3": 3, "ba": 3, "6": 6, "sau": 6, "9": 9, "chin": 9}.get(raw)


def _period(label: str, raw_text: str) -> dict[str, Any] | None:
    value = evidence_period_from_label(
        label,
        raw_text=raw_text,
        role="TABLE_PERIOD",
        source="B1_PDF_OCR_HEADER",
    ).to_dict()
    return value if value.get("type") != "UNKNOWN" else None


def _range(start: date, end: date, raw_text: str, label: str | None = None) -> dict[str, Any]:
    return {
        "type": "RANGE",
        "label": label or f"{start.isoformat()}/{end.isoformat()}",
        "start": start.isoformat(),
        "end": end.isoformat(),
        "raw_text": raw_text,
        "role": "TABLE_PERIOD",
        "source": "B1_PDF_OCR_HEADER",
    }


def _duration_range(months: int, endpoint: date, raw_text: str) -> dict[str, Any] | None:
    if endpoint.day != calendar.monthrange(endpoint.year, endpoint.month)[1]:
        return None
    start_month_index = endpoint.year * 12 + endpoint.month - months
    start_year, zero_based_month = divmod(start_month_index, 12)
    start = date(start_year, zero_based_month + 1, 1)
    if months == 3 and start.year == endpoint.year and start.month in {1, 4, 7, 10}:
        quarter = (start.month - 1) // 3 + 1
        return _period(f"{endpoint.year}-Q{quarter}", raw_text)
    if months == 6 and start.month == 1 and endpoint.month == 6:
        return _period(f"{endpoint.year}-H1", raw_text)
    if months == 6 and start.month == 7 and endpoint.month == 12:
        return _period(f"{endpoint.year}-H2", raw_text)
    return _range(start, endpoint, raw_text)


def _unique_periods(periods: list[dict[str, Any]]) -> list[dict[str, Any]]:
    indexed: dict[tuple[str, ...], dict[str, Any]] = {}
    for item in periods:
        key = period_key(item, reporting=False)
        if key is not None:
            indexed[key] = item
    return [indexed[key] for key in sorted(indexed)]


def recognize_temporal_text(text: str) -> TemporalRecognition:
    """Recognize one unambiguous source period; never use document/query context."""
    raw = re.sub(r"\s+", " ", text).strip()
    folded = fold_text(raw)
    if not folded:
        return TemporalRecognition("ABSTAIN", "EMPTY_TEMPORAL_TEXT", raw)
    dates = _dates(raw)
    hypotheses: list[dict[str, Any]] = []

    # Explicit start/end range has complete duration semantics.
    has_range_cue = "tu ngay" in folded and ("den ngay" in folded or "toi ngay" in folded)
    if has_range_cue and len(dates) >= 2 and dates[0] <= dates[1]:
        hypotheses.append(_range(dates[0], dates[1], raw))

    quarter_matches = list(QUARTER_RE.finditer(folded))
    years = [int(value) for value in YEAR_RE.findall(raw)]
    for match in quarter_matches:
        quarter = _quarter_number(match.group(1))
        possible_years = sorted(set(years or [item.year for item in dates]))
        if quarter is not None and len(possible_years) == 1:
            candidate = _period(f"{possible_years[0]}-Q{quarter}", raw)
            if candidate is not None:
                if dates:
                    expected_month = quarter * 3
                    expected_day = calendar.monthrange(possible_years[0], expected_month)[1]
                    if any((item.month, item.day) != (expected_month, expected_day) for item in dates):
                        continue
                hypotheses.append(candidate)

    duration_matches = list(DURATION_RE.finditer(folded))
    duration_values = sorted({
        value for match in duration_matches
        if (value := _duration_months(match.group(1))) is not None
    })
    for months in duration_values:
        if dates and ("ket thuc ngay" in folded or "den ngay" in folded or "toi ngay" in folded):
            if len(dates) == 1:
                candidate = _duration_range(months, dates[0], raw)
                if candidate is not None:
                    hypotheses.append(candidate)
        elif "dau nam" in folded:
            possible_years = sorted(set(years or [item.year for item in dates]))
            if len(possible_years) == 1:
                year = possible_years[0]
                if months == 3:
                    candidate = _period(f"{year}-Q1", raw)
                    if candidate is not None:
                        hypotheses.append(candidate)
                elif months == 6:
                    candidate = _period(f"{year}-H1", raw)
                    if candidate is not None:
                        hypotheses.append(candidate)
                elif months == 9:
                    hypotheses.append(_range(date(year, 1, 1), date(year, 9, 30), raw, f"{year}-9M"))

    if "luy ke" in folded and "dau nam" in folded and len(dates) == 1:
        hypotheses.append(_range(date(dates[0].year, 1, 1), dates[0], raw))

    explicit_point = any(cue in folded for cue in ("tai ngay", "tai thoi diem", "so du tai ngay"))
    if explicit_point and len(dates) == 1:
        candidate = _period(dates[0].isoformat(), raw)
        if candidate is not None:
            hypotheses.append(candidate)

    # A bare year is an explicit YEAR header only when no richer cue is present.
    if not hypotheses and len(years) == 1 and re.fullmatch(r"(?:nam\s+)?(?:19|20)\d{2}", folded):
        candidate = _period(str(years[0]), raw)
        if candidate is not None:
            hypotheses.append(candidate)

    unique = _unique_periods(hypotheses)
    if len(unique) == 1:
        return TemporalRecognition("PASS", "UNIQUE_SOURCE_TEMPORAL_EXPRESSION", raw, unique[0])
    if len(unique) > 1:
        return TemporalRecognition("ABSTAIN", "MULTIPLE_TEMPORAL_HYPOTHESES", raw)
    if dates and ("ket thuc ngay" in folded or "ky ket thuc" in folded):
        return TemporalRecognition("ABSTAIN", "END_DATE_WITHOUT_DURATION_SEMANTICS", raw)
    if dates:
        return TemporalRecognition("ABSTAIN", "DATE_WITHOUT_POINT_OR_DURATION_CUE", raw)
    return TemporalRecognition("ABSTAIN", "NO_TEMPORAL_EXPRESSION", raw)

