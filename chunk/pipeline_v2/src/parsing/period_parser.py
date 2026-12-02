"""Conservative Vietnamese financial period recognition."""

from __future__ import annotations

import re
import calendar
import unicodedata
from dataclasses import dataclass, replace
from datetime import date

from src.parsing.layout_parser import OCRLine


@dataclass(frozen=True)
class PeriodHeader:
    raw: str
    normalized: str
    x: float
    period_type: str = "POINT_IN_TIME"
    left: int | None = None
    top: int | None = None
    right: int | None = None
    bottom: int | None = None
    parent_text: str | None = None
    parent_bbox: dict[str, int] | None = None
    composite_normalized: str | None = None
    resolution_source: str | None = None
    relative_semantic: str | None = None

    @property
    def center_x(self) -> float:
        if self.left is not None and self.right is not None:
            return (self.left + self.right) / 2
        return self.x

    @property
    def effective_normalized(self) -> str:
        return self.composite_normalized or self.normalized

    def to_dict(self) -> dict[str, object]:
        output: dict[str, object] = {
            "raw": self.raw, "normalized": self.normalized,
            "period_type": self.period_type, "center_x": self.center_x,
            "bbox": ({"left": self.left, "top": self.top, "right": self.right,
                      "bottom": self.bottom} if self.left is not None else None),
        }
        if self.parent_text is not None:
            output["composite_header"] = {
                "parent": self.parent_text,
                "child": self.raw,
                "normalized": self.effective_normalized,
                "parent_bbox": self.parent_bbox,
            }
        if self.resolution_source is not None:
            output["resolution_source"] = self.resolution_source
        if self.relative_semantic is not None:
            output["relative_semantic"] = self.relative_semantic
        return output


@dataclass(frozen=True)
class TemporalHeaderParent:
    raw: str
    semantic: str
    quarter: int | None
    left: int
    top: int
    right: int
    bottom: int

    @property
    def center_x(self) -> float:
        return (self.left + self.right) / 2

    def bbox(self) -> dict[str, int]:
        return {"left": self.left, "top": self.top,
                "right": self.right, "bottom": self.bottom}


# Vietnamese financial statements commonly print compact dates with dots
# (for example ``30.9.2025``) as well as slashes or hyphens. A literal dot is
# accepted here; OCR-confused characters such as ``t`` or ``|`` are not
# silently repaired because their interpretation is not source-unique.
DATE_RE = re.compile(r"\b(0?[1-9]|[12]\d|3[01])\s*[/\.\-]\s*(0?[1-9]|1[0-2])\s*[/\.\-]\s*((?:19|20)\d{2})\b")
# Some embedded PDF text layers replace a date separator with the letter
# ``t`` (for example ``30t09t2025`` or ``31t03/2025``).  This pattern is
# deliberately restricted to a complete day-month-year token. Calendar
# validation below still applies, and the unmodified token remains raw_text.
OCR_T_DATE_RE = re.compile(r"\b(0?[1-9]|[12]\d|3[01])\s*[/\.\-tT]\s*(0?[1-9]|1[0-2])\s*[/\.\-tT]\s*((?:19|20)\d{2})\b")
DATE_WORD_RE = re.compile(r"(?i)\bngày\s+(\d{1,2})\s+tháng\s+(\d{1,2})\s+năm\s+((?:19|20)\d{2})\b")
QUARTER_RE = re.compile(
    r"(?i)\bqu[ýy]\s*(I{1,3}|IV|[1-4])\s*(?:(?:n[ăai]m)|[/\-])?\s*((?:19|20)\d{2})\b"
)
HALF_YEAR_RE = re.compile(r"(?i)\b6\s+tháng\s+đầu\s*năm\s+((?:19|20)\d{2})\b")
YEAR_RE = re.compile(r"(?i)\b(?:năm\s+)?((?:19|20)\d{2})\b")
DOCUMENT_PERIOD_RE = re.compile(
    r"(?i)(?:cho\s+kỳ|kỳ\s+hoạt\s+động|từ\s+ngày).{0,120}(?:đến|tới)\s+ngày"
)


def _fold_text(value: str) -> str:
    normalized = unicodedata.normalize("NFD", value.casefold().replace("đ", "d"))
    folded = "".join(character for character in normalized if unicodedata.category(character) != "Mn")
    return re.sub(r"[^a-z0-9]+", " ", folded).strip()


RELATIVE_HEADER_PATTERNS: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("END_PERIOD", ("so", "cuoi", "ky")),
    ("BEGIN_YEAR", ("so", "dau", "nam")),
    ("BEGIN_PERIOD", ("so", "dau", "ky")),
    ("PRIOR_YEAR_END", ("so", "cuoi", "nam", "truoc")),
    ("SAME_PERIOD_PREVIOUS_YEAR", ("cung", "ky", "nam", "truoc")),
    ("CURRENT_PERIOD", ("ky", "nay")),
    ("PREVIOUS_PERIOD", ("ky", "truoc")),
    ("CURRENT_PERIOD", ("nam", "nay")),
    ("PREVIOUS_PERIOD", ("nam", "truoc")),
)


def detect_relative_period_headers(
    line: OCRLine,
    reporting_period_detail: dict[str, object] | None,
) -> list[PeriodHeader]:
    """Detect relative temporal phrases, but never resolve their period.

    Chunking owns only source transcription and geometry. The reporting
    context argument is retained for API compatibility and intentionally not
    consulted. Canonical resolution and abstention belong to SG-STR.
    """
    del reporting_period_detail
    words = list(line.words)
    folded_words = [_fold_text(word.text) for word in words]
    candidates: list[tuple[int, int, str, PeriodHeader]] = []
    for semantic, tokens in RELATIVE_HEADER_PATTERNS:
        length = len(tokens)
        for start_index in range(0, len(words) - length + 1):
            if tuple(folded_words[start_index:start_index + length]) != tokens:
                continue
            selected = words[start_index:start_index + length]
            raw = " ".join(word.text for word in selected)
            candidates.append((
                start_index, start_index + length, semantic,
                PeriodHeader(
                    raw=raw,
                    normalized=f"RELATIVE:{semantic}",
                    x=float((selected[0].left + selected[-1].right) / 2),
                    period_type="RELATIVE",
                    left=selected[0].left,
                    top=min(word.top for word in selected),
                    right=selected[-1].right,
                    bottom=max(word.bottom for word in selected),
                    resolution_source="SOURCE_HEADER_UNRESOLVED",
                    relative_semantic=semantic,
                ),
            ))
    occupied: set[int] = set()
    selected_headers: list[PeriodHeader] = []
    for start_index, end_index, _, header in sorted(
        candidates, key=lambda item: (-(item[1] - item[0]), item[0]),
    ):
        span = set(range(start_index, end_index))
        if span & occupied:
            continue
        occupied.update(span)
        selected_headers.append(header)
    return sorted(selected_headers, key=lambda item: item.center_x)


def temporal_parent_semantics(text: str) -> tuple[str, int | None] | None:
    """Classify an explicit duration parent without using document-level context."""
    folded = _fold_text(text)
    quarter_match = re.fullmatch(r"quy\s+(i{1,3}|iv|[1-4])\s+ket\s+thuc\s+ngay", folded)
    if quarter_match:
        raw_quarter = quarter_match.group(1).upper()
        quarter = {"I": 1, "II": 2, "III": 3, "IV": 4}.get(
            raw_quarter, int(raw_quarter) if raw_quarter.isdigit() else None,
        )
        return ("QUARTER", quarter) if quarter else None
    if (
        re.fullmatch(r"giai\s+doan\s+(?:6|sau)\s+thang\s+ket\s+thuc\s+ngay", folded)
        or re.fullmatch(r"(?:6|sau)\s+thang\s+dau\s+nam(?:\s+ket\s+thuc\s+ngay)?", folded)
        or re.fullmatch(r"luy\s+ke\s+(?:6|sau)\s+thang(?:\s+ket\s+thuc\s+ngay)?", folded)
    ):
        return "HALF_YEAR", 1
    if re.fullmatch(r"nam\s+ket\s+thuc\s+ngay", folded):
        return "YEAR", None
    return None


def detect_temporal_parent_headers(line: OCRLine) -> list[TemporalHeaderParent]:
    """Detect non-overlapping semantic parent spans on one OCR header line."""
    words = list(line.words)
    candidates: list[tuple[int, int, TemporalHeaderParent]] = []
    for start in range(len(words)):
        for length in range(3, min(8, len(words) - start) + 1):
            subset = words[start:start + length]
            raw = " ".join(word.text for word in subset)
            semantics = temporal_parent_semantics(raw)
            if semantics is None:
                continue
            semantic, quarter = semantics
            candidates.append((start, start + length, TemporalHeaderParent(
                raw=raw, semantic=semantic, quarter=quarter,
                left=subset[0].left, top=min(word.top for word in subset),
                right=subset[-1].right, bottom=max(word.bottom for word in subset),
            )))
    selected: list[tuple[int, int, TemporalHeaderParent]] = []
    occupied: set[int] = set()
    for start, end, parent in sorted(candidates, key=lambda item: (-(item[1] - item[0]), item[0])):
        indexes = set(range(start, end))
        if indexes & occupied:
            continue
        selected.append((start, end, parent))
        occupied.update(indexes)
    return [item[2] for item in sorted(selected, key=lambda item: item[2].left)]


def _composite_label(parent: TemporalHeaderParent, child_label: str) -> str | None:
    match = re.fullmatch(r"((?:19|20)\d{2})-(\d{2})-(\d{2})", child_label)
    if not match:
        return None
    year, month, day = map(int, match.groups())
    if parent.semantic == "QUARTER" and parent.quarter:
        end_month = parent.quarter * 3
        if (month, day) != (end_month, calendar.monthrange(year, end_month)[1]):
            return None
        return f"{year}-Q{parent.quarter}"
    if parent.semantic == "HALF_YEAR":
        return f"{year}-H1" if (month, day) == (6, 30) else None
    if parent.semantic == "YEAR":
        return str(year) if (month, day) == (12, 31) else None
    return None


def compose_temporal_headers(
    parents: list[TemporalHeaderParent], headers: list[PeriodHeader], page_width: int,
) -> tuple[list[PeriodHeader], str, list[dict[str, object]]]:
    """Assign child columns to parent spans; ambiguous geometry is never inferred."""
    if not parents:
        return list(headers), "NOT_DETECTED", []
    padding = max(12.0, page_width * 0.04)
    assignments: dict[int, list[int]] = {index: [] for index in range(len(parents))}
    ambiguous = False
    for header_index, header in enumerate(headers):
        matches = [
            parent_index for parent_index, parent in enumerate(parents)
            if parent.left - padding <= header.center_x <= parent.right + padding
        ]
        if len(matches) == 1:
            assignments[matches[0]].append(header_index)
        else:
            ambiguous = True

    composed_by_index: dict[int, PeriodHeader] = {}
    groups: list[dict[str, object]] = []
    for parent_index, parent in enumerate(parents):
        child_indexes = assignments[parent_index]
        composite_headers: list[dict[str, object]] = []
        if len(child_indexes) < 2:
            ambiguous = True
        for header_index in child_indexes:
            header = headers[header_index]
            normalized = _composite_label(parent, header.normalized)
            if normalized is None:
                ambiguous = True
            composite_headers.append({
                "parent": parent.raw, "child": header.raw,
                "normalized": normalized,
            })
            if normalized is not None:
                composed_by_index[header_index] = replace(
                    header, parent_text=parent.raw, parent_bbox=parent.bbox(),
                    composite_normalized=normalized,
                    period_type="YEAR" if parent.semantic == "YEAR" else "PERIOD_RANGE",
                )
        groups.append({
            "parent_text": parent.raw,
            "parent_bbox": parent.bbox(),
            "semantic": parent.semantic,
            "child_headers": [headers[index].raw for index in child_indexes],
            "composite_headers": composite_headers,
        })

    if ambiguous or len(composed_by_index) != len(headers):
        return list(headers), "NEEDS_REVIEW", groups
    return [composed_by_index[index] for index in range(len(headers))], "CONFIRMED", groups


def is_document_period_text(text: str) -> bool:
    """Identify reporting-period prose that must never become table columns."""
    normalized = re.sub(r"\s+", " ", text).strip()
    if DOCUMENT_PERIOD_RE.search(normalized):
        return True
    lowered = normalized.casefold()
    return (
        "cho kỳ hoạt động" in lowered
        or ("từ ngày" in lowered and ("đến ngày" in lowered or "tới ngày" in lowered))
        or bool(re.search(r"\bđến\s+ngày\s+\d{1,2}\s+tháng\s+\d{1,2}\s+năm\s+\d{4}\b", lowered))
    )


def period_type(raw: str) -> str:
    if is_document_period_text(raw):
        return "DOCUMENT_PERIOD"
    if QUARTER_RE.fullmatch(re.sub(r"\s+", " ", raw).strip()):
        return "QUARTER"
    if HALF_YEAR_RE.fullmatch(re.sub(r"\s+", " ", raw).strip()):
        return "PERIOD_RANGE"
    if YEAR_RE.fullmatch(re.sub(r"\s+", " ", raw).strip()):
        return "YEAR"
    return "POINT_IN_TIME"


def normalize_period_header(raw: str) -> str | None:
    """Normalize only unambiguous dates, years and Vietnamese quarter labels."""
    value = re.sub(r"\s+", " ", raw).strip()
    match = DATE_RE.fullmatch(value) or DATE_WORD_RE.fullmatch(value)
    if match is None and "t" in value.casefold():
        match = OCR_T_DATE_RE.fullmatch(value)
    if match:
        day, month, year = map(int, match.groups())
        try:
            return date(year, month, day).isoformat()
        except ValueError:
            return None
    match = QUARTER_RE.fullmatch(value)
    if match:
        quarter_raw, year = match.groups()
        quarter_map = {"I": 1, "II": 2, "III": 3, "IV": 4}
        quarter = quarter_map.get(quarter_raw.upper(), int(quarter_raw) if quarter_raw.isdigit() else 0)
        return f"{year}-Q{quarter}" if quarter else None
    match = HALF_YEAR_RE.fullmatch(value)
    if match:
        return f"{match.group(1)}-H1"
    match = YEAR_RE.fullmatch(value)
    return match.group(1) if match else None


def detect_period_headers(line: OCRLine) -> list[PeriodHeader]:
    """Detect period tokens/ngrams and retain their raw form and spatial right edge."""
    candidates: list[PeriodHeader] = []
    document_period_line = is_document_period_text(line.text)
    words = list(line.words)
    for start in range(len(words)):
        for length in range(1, min(6, len(words) - start) + 1):
            subset = words[start:start + length]
            raw = " ".join(word.text for word in subset)
            normalized = normalize_period_header(raw)
            if normalized:
                candidates.append(PeriodHeader(
                    raw, normalized, float((subset[0].left + subset[-1].right) / 2),
                    "DOCUMENT_PERIOD" if document_period_line else period_type(raw),
                    subset[0].left, min(word.top for word in subset),
                    subset[-1].right, max(word.bottom for word in subset),
                ))
    candidates.sort(key=lambda item: (item.x, -len(item.raw)))
    deduplicated: list[PeriodHeader] = []
    for candidate in candidates:
        if candidate.period_type == "YEAR" and any(
            existing.period_type in {"QUARTER", "PERIOD_RANGE"}
            and existing.left is not None and candidate.left is not None
            and existing.left <= candidate.left and existing.right >= candidate.right
            for existing in deduplicated
        ):
            continue
        if any(abs(candidate.center_x - existing.center_x) < 10 and candidate.normalized == existing.normalized
               for existing in deduplicated):
            continue
        if any(candidate.raw in existing.raw and candidate.normalized == existing.normalized
               and abs(candidate.center_x - existing.center_x) < max(20, len(existing.raw) * 8)
               for existing in deduplicated):
            continue
        deduplicated.append(candidate)
    return deduplicated


def detect_split_half_year_headers(line: OCRLine, following_line: OCRLine) -> list[PeriodHeader]:
    """Join a multi-row `6 tháng đầu năm` header with its year below."""
    words = list(line.words)
    years = [word for word in following_line.words if re.fullmatch(r"(?:19|20)\d{2}", word.text)]
    output: list[PeriodHeader] = []
    for start in range(len(words)):
        subset = words[start:start + 4]
        phrase = " ".join(word.text for word in subset)
        folded = phrase.casefold().replace("đầunăm", "đầu năm")
        if re.match(r"6\s+tháng\s+đầu\s+năm(?:\s|$)", folded):
            subset = subset[:3] if subset[2].text.casefold() == "đầunăm" else subset[:4]
        else:
            continue
        phrase_center = (subset[0].left + subset[-1].right) / 2
        candidates = [year for year in years
                      if subset[0].left <= year.center_x <= subset[-1].right]
        if not candidates:
            continue
        year = min(candidates, key=lambda item: abs(item.center_x - phrase_center))
        raw = f"{phrase.replace('đầunăm', 'đầu năm')} {year.text}"
        output.append(PeriodHeader(
            raw=raw, normalized=f"{year.text}-H1", x=year.center_x,
            period_type="PERIOD_RANGE", left=subset[0].left,
            top=min(subset[0].top, year.top), right=subset[-1].right,
            bottom=max(subset[-1].bottom, year.bottom),
        ))
    return output
