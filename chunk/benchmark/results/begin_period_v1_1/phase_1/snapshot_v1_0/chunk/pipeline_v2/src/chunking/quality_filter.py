"""Auditable quality rules tuned for Vietnamese financial documents."""

from __future__ import annotations

import re
from collections import Counter, defaultdict
from collections.abc import Iterable

from src.schemas.models import Chunk

REJECTION_REASONS = (
    "EMPTY", "TOO_SHORT", "ONLY_NUMBERS", "MOSTLY_PUNCTUATION",
    "DIGITAL_SIGNATURE", "HEADER_FOOTER", "LOW_INFORMATION",
    "BROKEN_TABLE", "DUPLICATE",
)

STRONG_SIGNATURE_PATTERNS = (
    re.compile(r"\bdigitally\s+signed\s+by\b", re.IGNORECASE),
    re.compile(r"\bi\s+am\s+the\s+author\s+of\s+this\s+document\b", re.IGNORECASE),
)
SIGNATURE_PATTERNS = (
    re.compile(r"(?:^|\s)dn\s*:", re.IGNORECASE),
    re.compile(r"(?:^|\s)reason\s*:", re.IGNORECASE),
    re.compile(r"(?:^|\s)location\s*:", re.IGNORECASE),
    re.compile(r"(?:^|\s)date\s*:", re.IGNORECASE),
    re.compile(r"\bsignature\b", re.IGNORECASE),
    re.compile(r"\bký\s+số\b", re.IGNORECASE),
    re.compile(r"\bđược\s+ký\s+bởi\b", re.IGNORECASE),
)
FINANCIAL_TERMS = (
    "tài sản", "nguồn vốn", "doanh thu", "lợi nhuận", "chi phí", "dòng tiền",
    "tiền và tương đương tiền", "phải thu", "phải trả", "vốn chủ sở hữu",
    "báo cáo tài chính", "bảng cân đối", "kết quả hoạt động", "thuế", "cổ phiếu",
    "assets", "liabilities", "revenue", "profit", "cash flow", "equity", "income",
)


def normalized_chunk_text(text: str) -> str:
    """Normalize whitespace/case while retaining numbers and financial punctuation."""
    return re.sub(r"\s+", " ", text).strip().casefold()


def looks_like_digital_signature(text: str) -> bool:
    """Detect signature blocks using one strong or at least two weak signals.

    ``Date:`` alone is intentionally insufficient.
    """
    normalized = normalized_chunk_text(text)
    if any(pattern.search(normalized) for pattern in STRONG_SIGNATURE_PATTERNS):
        return True
    matches = sum(bool(pattern.search(normalized)) for pattern in SIGNATURE_PATTERNS)
    return matches >= 2


def has_meaningful_table_context(chunk: Chunk) -> bool:
    """Return whether a table row retains its label and column semantics."""
    return (
        chunk.chunk_type == "table_row"
        and bool(chunk.context.row_label)
        and bool(chunk.context.column_headers)
        and bool(chunk.context.table_title or chunk.context.section or chunk.context.unit or chunk.text.strip())
    )


def has_financial_information(text: str) -> bool:
    """Recognize common Vietnamese/English financial concepts."""
    normalized = normalized_chunk_text(text)
    return any(term in normalized for term in FINANCIAL_TERMS)


def _only_numbers(text: str) -> bool:
    stripped = re.sub(r"[\s\d.,()%+\-–—:/]", "", text)
    return stripped == "" and any(character.isdigit() for character in text)


def _context_key(chunk: Chunk) -> tuple[object, ...]:
    context = chunk.context
    return (context.section, context.table_title, context.row_label,
            context.column_headers, context.unit, chunk.chunk_type)


def validate_chunk(
    chunk: Chunk,
    *,
    min_chars: int = 80,
    seen_keys: set[tuple[object, ...]] | None = None,
    repeated_across_pages: bool = False,
) -> tuple[bool, list[str]]:
    """Validate one chunk and return all applicable rejection reasons."""
    text = chunk.text.strip()
    reasons: list[str] = []
    table_context = has_meaningful_table_context(chunk)
    contextual_text = bool(chunk.context.section or chunk.context.table_title)

    if not text:
        reasons.append("EMPTY")
    if text and len(text) < min_chars and not table_context:
        reasons.append("TOO_SHORT")
    if text and _only_numbers(text):
        reasons.append("ONLY_NUMBERS")
    if text:
        visible = [character for character in text if not character.isspace()]
        alphanumeric = sum(character.isalnum() for character in visible)
        if visible and alphanumeric / len(visible) < 0.25:
            reasons.append("MOSTLY_PUNCTUATION")
    if text and looks_like_digital_signature(text):
        reasons.append("DIGITAL_SIGNATURE")
    if chunk.chunk_type == "table_row" and not table_context:
        reasons.append("BROKEN_TABLE")
    if chunk.chunk_type == "text":
        is_page_marker = bool(re.fullmatch(r"(?i)(?:trang|page)?\s*\d+\s*(?:/\s*\d+)?", text))
        if is_page_marker or (repeated_across_pages and len(text) <= 200):
            reasons.append("HEADER_FOOTER")

    words = re.findall(r"[^\W\d_]+", text, flags=re.UNICODE)
    low_information = (
        bool(text)
        and not table_context
        and not contextual_text
        and not has_financial_information(text)
        and (len(text) < max(120, min_chars) or len(words) <= 5)
    )
    if low_information:
        reasons.append("LOW_INFORMATION")

    normalized = normalized_chunk_text(text)
    if seen_keys is not None and normalized:
        duplicate_key = (chunk.document_id, chunk.page, _context_key(chunk), normalized)
        if duplicate_key in seen_keys:
            reasons.append("DUPLICATE")
        else:
            seen_keys.add(duplicate_key)
    return not reasons, reasons


def is_valid_chunk(
    chunk: Chunk,
    seen_texts: set[object] | None = None,
    min_chars: int = 80,
) -> tuple[bool, list[str]]:
    """Backward-compatible alias for callers using the v1 function name."""
    return validate_chunk(chunk, min_chars=min_chars, seen_keys=seen_texts)  # type: ignore[arg-type]


def _repeated_short_texts(chunks: Iterable[Chunk]) -> set[tuple[str, str]]:
    pages: dict[tuple[str, str], set[int]] = defaultdict(set)
    types: dict[tuple[str, str], set[str]] = defaultdict(set)
    for chunk in chunks:
        normalized = normalized_chunk_text(chunk.text)
        if normalized and len(normalized) <= 200:
            key = (chunk.document_id, normalized)
            pages[key].add(chunk.page)
            types[key].add(chunk.chunk_type)
    return {key for key, page_numbers in pages.items()
            if len(page_numbers) >= 2 and types[key] == {"text"}}


def filter_chunks(chunks: list[Chunk], min_chars: int = 80) -> tuple[list[Chunk], list[dict[str, object]], Counter[str]]:
    """Filter ordered chunks and produce flat, audit-friendly rejection rows."""
    clean: list[Chunk] = []
    rejected: list[dict[str, object]] = []
    reason_counts: Counter[str] = Counter()
    seen: set[tuple[object, ...]] = set()
    repeated = _repeated_short_texts(chunks)
    for chunk in chunks:
        normalized = normalized_chunk_text(chunk.text)
        valid, reasons = validate_chunk(
            chunk,
            min_chars=min_chars,
            seen_keys=seen,
            repeated_across_pages=(chunk.document_id, normalized) in repeated,
        )
        if valid:
            clean.append(chunk)
        else:
            rejected.append({**chunk.to_dict(), "rejection_reasons": reasons})
            reason_counts.update(reasons)
    return clean, rejected, reason_counts
