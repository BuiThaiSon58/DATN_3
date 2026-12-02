"""Financial statement unit detection without scaling values."""

from __future__ import annotations

import re
from dataclasses import dataclass


@dataclass(frozen=True)
class UnitInfo:
    raw: str
    normalized: str
    source: str = "PAGE_TEXT"
    scope: str = "PAGE"


UNIT_PATTERNS = (
    (re.compile(r"(?i)(?:đơn\s*vị\s*[:：]?\s*)?tỷ\s+đồng"), "VND_BILLION"),
    (re.compile(r"(?i)(?:đơn\s*vị\s*[:：]?\s*)?triệu\s+đồng"), "VND_MILLION"),
    (re.compile(r"(?i)(?:đơn\s*vị\s*[:：]?\s*)?nghìn\s+đồng"), "VND_THOUSAND"),
    (re.compile(r"(?i)(?:đơn\s*vị\s*[:：]?\s*)?(?:việt\s*nam\s*)?đồng\b"), "VND"),
    (re.compile(r"(?i)(?:đơn\s*vị\s*[:：]?\s*)?VND\b"), "VND"),
)


def detect_unit(text: str, *, source: str = "PAGE_TEXT", scope: str = "PAGE") -> UnitInfo | None:
    """Return raw and normalized unit; numeric values remain unscaled."""
    for pattern, normalized in UNIT_PATTERNS:
        match = pattern.search(text)
        if match:
            return UnitInfo(match.group(0).strip(), normalized, source, scope)
    return None
