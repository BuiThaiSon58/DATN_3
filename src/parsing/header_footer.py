"""Document-wide repeated margin detection before table analysis."""

from __future__ import annotations

import re
import unicodedata
from collections import defaultdict

from src.parsing.layout_parser import OCRLine
from src.parsing.period_parser import is_document_period_text


def normalize_margin_text(text: str) -> str:
    """Normalize OCR variants conservatively for repeated-line comparison."""
    folded = unicodedata.normalize("NFD", text.casefold()).replace("đ", "d")
    folded = "".join(character for character in folded if not unicodedata.combining(character))
    folded = re.sub(r"\d+", "#", folded)
    folded = re.sub(r"[^a-z#]+", " ", folded)
    return re.sub(r"\s+", " ", folded).strip()


def _auxiliary_non_content(text: str, *, at_top: bool, at_bottom: bool) -> bool:
    lowered = re.sub(r"\s+", " ", text).casefold()
    if at_bottom and re.fullmatch(r"[|il\s]*\d+[|il\s]*", lowered):
        return True
    if not at_top:
        return False
    if is_document_period_text(lowered):
        return True
    patterns = (
        r"\b(?:thành phố|phường|quận)\b.*\b(?:hà nội|việt nam|cầu giấy)\b",
        r"\b(?:số|địa chỉ)\s+\d+.*\b(?:phố|đường)\b",
        r"\bcông ty\s+cổ phần\b",
        r"\bmẫu\s+số\b",
        r"\bcho\s+kỳ\s+hoạt\s+động\b",
        r"\bđến\s+ngày\s+\d+\s+tháng\b",
        r"\b(?:điện thoại|fax|email|website)\b",
    )
    return any(re.search(pattern, lowered) for pattern in patterns)


def detect_repeated_page_margins(
    page_lines: dict[int, tuple[list[OCRLine], int]],
    *,
    header_top_ratio: float = 0.15,
    footer_bottom_ratio: float = 0.90,
    repeated_min_pages: int = 3,
) -> dict[int, set[str]]:
    """Return normalized NON_CONTENT margin lines for every page."""
    occurrences: dict[str, set[int]] = defaultdict(set)
    margin_lines: dict[int, list[tuple[str, bool, bool, str]]] = defaultdict(list)
    for page, (lines, height) in page_lines.items():
        for line in lines:
            at_top = line.top / max(1, height) <= header_top_ratio
            at_bottom = line.bottom / max(1, height) >= footer_bottom_ratio
            if not (at_top or at_bottom):
                continue
            normalized = normalize_margin_text(line.text)
            if not normalized:
                continue
            occurrences[normalized].add(page)
            margin_lines[page].append((normalized, at_top, at_bottom, line.text))
    repeated = {text for text, pages in occurrences.items() if len(pages) >= repeated_min_pages}
    result: dict[int, set[str]] = defaultdict(set)
    for page, lines in margin_lines.items():
        for normalized, at_top, at_bottom, raw in lines:
            if normalized in repeated or _auxiliary_non_content(raw, at_top=at_top, at_bottom=at_bottom):
                result[page].add(normalized)
    return dict(result)


def detect_page_header_footer(
    line: OCRLine,
    page_height: int,
    repeated_margin_texts: set[str],
    *,
    header_top_ratio: float = 0.15,
    footer_bottom_ratio: float = 0.90,
) -> bool:
    """Classify one line from repetition, position and auxiliary patterns."""
    at_top = line.top / max(1, page_height) <= header_top_ratio
    at_bottom = line.bottom / max(1, page_height) >= footer_bottom_ratio
    if not (at_top or at_bottom):
        return False
    normalized = normalize_margin_text(line.text)
    return normalized in repeated_margin_texts or _auxiliary_non_content(
        line.text, at_top=at_top, at_bottom=at_bottom,
    )
