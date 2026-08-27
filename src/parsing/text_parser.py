"""Text cleanup and repeated margin-line removal."""

from __future__ import annotations

import re
from collections import Counter
from collections.abc import Sequence


def normalize_line(line: str) -> str:
    """Collapse horizontal whitespace while retaining line boundaries."""
    return re.sub(r"[\t \u00a0]+", " ", line).strip()


def normalize_page_text(text: str) -> str:
    """Normalize a page while retaining blank lines as paragraph boundaries."""
    lines = [normalize_line(line) for line in text.replace("\r\n", "\n").replace("\r", "\n").split("\n")]
    result: list[str] = []
    for line in lines:
        if line or (result and result[-1]):
            result.append(line)
    return "\n".join(result).strip()


def find_repeated_margin_lines(page_texts: Sequence[str], ratio: float = 0.6) -> set[str]:
    """Find short lines repeated in the first/last three lines across pages."""
    if len(page_texts) < 2:
        return set()
    counts: Counter[str] = Counter()
    for text in page_texts:
        lines = [normalize_line(line) for line in text.splitlines() if normalize_line(line)]
        candidates = set(lines[:3] + lines[-3:])
        counts.update(line for line in candidates if 1 < len(line) <= 160)
    threshold = max(2, int(len(page_texts) * ratio + 0.999))
    return {line for line, count in counts.items() if count >= threshold}


def remove_repeated_margin_lines(text: str, repeated_lines: set[str]) -> str:
    """Remove exact normalized header/footer lines identified document-wide."""
    if not repeated_lines:
        return normalize_page_text(text)
    kept = [line for line in text.splitlines() if normalize_line(line) not in repeated_lines]
    return normalize_page_text("\n".join(kept))

