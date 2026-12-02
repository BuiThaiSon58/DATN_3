"""Canonical period parsing with role-aware evidence inclusion."""

from __future__ import annotations

import calendar
import re
from datetime import date

from src.parsing.date_role_classifier import PeriodCandidate, classify_date_role
from src.parsing.period_parser import temporal_parent_semantics
from src.schemas.models import EvidencePeriod, ReportingPeriodDetail

DATE_RE = re.compile(r"\b(0?[1-9]|[12]\d|3[01])\s*[/\-]\s*(0?[1-9]|1[0-2])\s*[/\-]\s*((?:19|20)\d{2})\b")
DATE_WORD_RE = re.compile(r"(?i)\bngày\s+(\d{1,2})\s+tháng\s+(\d{1,2})\s+năm\s+((?:19|20)\d{2})\b")
QUARTER_RE = re.compile(r"(?i)\b(?:qu[ýy]\s*|Q)(I{1,3}|IV|[1-4])\s*(?:(?:n[ăai]m)|[/\-])?\s*=*\s*((?:19|20)\d{2})\b")
HALF_YEAR_RE = re.compile(r"(?i)\b(?:6\s+tháng\s+đầu\s*năm|H1\s*[/\-]?)\s*=*\s*((?:19|20)\d{2})\b")
ISO_DATE_RE = re.compile(r"^((?:19|20)\d{2})-(0[1-9]|1[0-2])-([0-2]\d|3[01])$")
DOCUMENT_RANGE_RE = re.compile(
    r"(?i)\b(?:giai\s*đoạn|cho\s+kỳ|kỳ\s+hoạt\s+động)\s+từ\s+ngày\s+"
    r"(\d{1,2})\s*[/\-]\s*(\d{1,2})\s*[/\-]\s*((?:19|20)\d{2})\s+"
    r"(?:đến|tới)\s+ngày\s+(\d{1,2})\s*[/\-]\s*(\d{1,2})\s*[/\-]\s*((?:19|20)\d{2})\b"
)


def _quarter_number(raw: str) -> int | None:
    mapping = {"I": 1, "II": 2, "III": 3, "IV": 4}
    return mapping.get(raw.upper(), int(raw) if raw.isdigit() else None)


def range_for_quarter(year: int, quarter: int) -> tuple[str, str]:
    start_month = 1 + (quarter - 1) * 3
    end_month = start_month + 2
    return f"{year:04d}-{start_month:02d}-01", f"{year:04d}-{end_month:02d}-{calendar.monthrange(year, end_month)[1]:02d}"


def range_for_half_year(year: int, half: int) -> tuple[str, str]:
    return ((f"{year:04d}-01-01", f"{year:04d}-06-30") if half == 1
            else (f"{year:04d}-07-01", f"{year:04d}-12-31"))


def evidence_period_from_label(
    label: str | None, *, raw_text: str | None = None,
    role: str = "EVIDENCE_PERIOD", source: str = "PARAGRAPH_TEXT",
) -> EvidencePeriod:
    """Convert one canonical label to POINT/RANGE/YEAR without guessing."""
    if not label:
        return EvidencePeriod("UNKNOWN", raw_text=raw_text, role=role, source=source)
    match = ISO_DATE_RE.fullmatch(label)
    if match:
        try:
            normalized = date(*map(int, match.groups())).isoformat()
        except ValueError:
            return EvidencePeriod("UNKNOWN", raw_text=raw_text, role=role, source=source)
        return EvidencePeriod("POINT_IN_TIME", normalized, date=normalized,
                              raw_text=raw_text, role=role, source=source)
    match = re.fullmatch(r"((?:19|20)\d{2})-Q([1-4])", label)
    if match:
        year, quarter = map(int, match.groups())
        start, end = range_for_quarter(year, quarter)
        return EvidencePeriod("RANGE", label, start=start, end=end,
                              raw_text=raw_text, role=role, source=source)
    match = re.fullmatch(r"((?:19|20)\d{2})-H([12])", label)
    if match:
        year, half = map(int, match.groups())
        start, end = range_for_half_year(year, half)
        return EvidencePeriod("RANGE", label, start=start, end=end,
                              raw_text=raw_text, role=role, source=source)
    if re.fullmatch(r"(?:19|20)\d{2}", label):
        year = int(label)
        return EvidencePeriod("YEAR", label, start=f"{year}-01-01", end=f"{year}-12-31",
                              raw_text=raw_text, role=role, source=source)
    match = re.fullmatch(r"(\d{4}-\d{2}-\d{2})/(\d{4}-\d{2}-\d{2})", label)
    if match:
        return EvidencePeriod("RANGE", label, start=match.group(1), end=match.group(2),
                              raw_text=raw_text, role=role, source=source)
    return EvidencePeriod("UNKNOWN", label=label, raw_text=raw_text, role=role, source=source)


def evidence_period_from_table_header(
    child_label: str | None, *, raw_text: str | None = None,
    parent_text: str | None = None, role: str = "TABLE_PERIOD",
    source: str = "TABLE_COLUMN_HEADER",
) -> EvidencePeriod:
    """Apply explicit hierarchical table semantics before date-only parsing."""
    effective_label = child_label
    semantics = temporal_parent_semantics(parent_text) if parent_text else None
    match = ISO_DATE_RE.fullmatch(child_label or "")
    if semantics and match:
        year, month, day = map(int, match.groups())
        semantic, number = semantics
        if semantic == "QUARTER" and number:
            end_month = number * 3
            if (month, day) == (end_month, calendar.monthrange(year, end_month)[1]):
                effective_label = f"{year}-Q{number}"
        elif semantic == "HALF_YEAR" and (month, day) == (6, 30):
            effective_label = f"{year}-H1"
        elif semantic == "YEAR" and (month, day) == (12, 31):
            effective_label = str(year)
    return evidence_period_from_label(
        effective_label, raw_text=raw_text, role=role, source=source,
    )


def reporting_period_detail(label: str | None) -> ReportingPeriodDetail | None:
    if not label:
        return None
    match = re.fullmatch(r"((?:19|20)\d{2})-Q([1-4])", label)
    if match:
        year, quarter = map(int, match.groups())
        start, end = range_for_quarter(year, quarter)
        return ReportingPeriodDetail(label, "QUARTER", year, quarter, start, end)
    match = re.fullmatch(r"((?:19|20)\d{2})-H([12])", label)
    if match:
        year, half = map(int, match.groups())
        start, end = range_for_half_year(year, half)
        return ReportingPeriodDetail(label, "HALF_YEAR", year, None, start, end)
    if re.fullmatch(r"(?:19|20)\d{2}", label):
        year = int(label)
        return ReportingPeriodDetail(label, "YEAR", year, None, f"{year}-01-01", f"{year}-12-31")
    return ReportingPeriodDetail(label, "UNKNOWN")


def _candidate(period: EvidencePeriod, raw: str, role: str, source: str,
               rejection: str | None) -> PeriodCandidate:
    return PeriodCandidate(raw, period.label, period.type, role, source, period.date,
                           period.start, period.end, rejection_reason=rejection)


def extract_period_candidates(text: str) -> tuple[PeriodCandidate, ...]:
    """Find period mentions and classify their semantic role before inclusion."""
    candidates: list[PeriodCandidate] = []
    occupied: list[tuple[int, int]] = []
    for match in DOCUMENT_RANGE_RE.finditer(text):
        start_day, start_month, start_year, end_day, end_month, end_year = map(int, match.groups())
        try:
            start = date(start_year, start_month, start_day).isoformat()
            end = date(end_year, end_month, end_day).isoformat()
        except ValueError:
            continue
        label = f"{start}/{end}"
        if start_month == 1 and start_day == 1 and end_month == 6 and end_day == 30 and start_year == end_year:
            label = f"{start_year}-H1"
        candidates.append(PeriodCandidate(
            match.group(0), label, "RANGE", "DOCUMENT_PERIOD", "DOCUMENT_HEADER",
            start=start, end=end, rejection_reason="DOCUMENT_PERIOD_ONLY",
        ))
        occupied.append(match.span())
    for pattern, kind in ((QUARTER_RE, "quarter"), (HALF_YEAR_RE, "half")):
        for match in pattern.finditer(text):
            if any(start <= match.start() < end for start, end in occupied):
                continue
            raw = match.group(0)
            if kind == "quarter":
                quarter = _quarter_number(match.group(1))
                label = f"{match.group(2)}-Q{quarter}" if quarter else None
            else:
                label = f"{match.group(1)}-H1"
            role, source, rejection = classify_date_role(text, raw)
            if role == "OTHER_DATE":
                role, source, rejection = "EVIDENCE_PERIOD", "PARAGRAPH_TEXT", None
            period = evidence_period_from_label(label, raw_text=raw, role=role, source=source)
            candidates.append(_candidate(period, raw, role, source, rejection))
            occupied.append(match.span())
    for pattern in (DATE_RE, DATE_WORD_RE):
        for match in pattern.finditer(text):
            if any(start <= match.start() < end for start, end in occupied):
                continue
            day, month, year = map(int, match.groups())
            try:
                label = date(year, month, day).isoformat()
            except ValueError:
                continue
            raw = match.group(0)
            role, source, rejection = classify_date_role(text, raw)
            period = evidence_period_from_label(label, raw_text=raw, role=role, source=source)
            candidates.append(_candidate(period, raw, role, source, rejection))
    return tuple(candidates)


def extract_evidence_periods(text: str) -> tuple[EvidencePeriod, ...]:
    periods: list[EvidencePeriod] = []
    seen: set[tuple[str | None, str | None, str | None, str | None]] = set()
    for candidate in extract_period_candidates(text):
        if not candidate.included:
            continue
        period = EvidencePeriod(
            candidate.type or "UNKNOWN", candidate.normalized_label, candidate.date,
            candidate.start, candidate.end, candidate.raw_text, candidate.role, candidate.source,
        )
        key = (period.type, period.label, period.start, period.end)
        if key not in seen:
            periods.append(period)
            seen.add(key)
    return tuple(periods)
