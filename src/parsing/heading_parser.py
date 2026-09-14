"""Rule-based financial statement heading detection."""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass


@dataclass(frozen=True)
class Heading:
    statement_type: str
    raw_title: str


def _fold(text: str) -> str:
    normalized = unicodedata.normalize("NFD", text.upper()).replace("Đ", "D")
    return re.sub(r"\s+", " ", "".join(character for character in normalized if not unicodedata.combining(character)))


HEADING_PATTERNS = (
    ("REVIEW_REPORT", ("BAO CAO SOAT XET",)),
    (
        "MANAGEMENT_REPORT",
        (
            "BAO CAO CUA BAN TONG GIAM DOC",
            "BAO CAO CUA BAN GIAM DOC",
            "BAO CAO CUA BAN DIEU HANH",
        ),
    ),
    ("TABLE_OF_CONTENTS", ("MUC LUC",)),
    ("CORPORATE_INFORMATION", ("THONG TIN VE CONG TY", "THONG TIN DOANH NGHIEP")),
    ("BALANCE_SHEET", ("BANG CAN DOI KE TOAN", "BAO CAO TINH HINH TAI CHINH")),
    ("INCOME_STATEMENT", ("BAO CAO KET QUA HOAT DONG KINH DOANH", "KET QUA HOAT DONG KINH DOANH")),
    ("CASH_FLOW", ("BAO CAO LUU CHUYEN TIEN TE", "LUU CHUYEN TIEN TE")),
    ("NOTES", ("THUYET MINH BAO CAO TAI CHINH",)),
)


def detect_heading(text: str) -> Heading | None:
    """Return a statement heading and its untouched raw text."""
    folded = _fold(text)
    for statement_type, patterns in HEADING_PATTERNS:
        if any(pattern in folded for pattern in patterns):
            return Heading(statement_type, re.sub(r"\s+", " ", text).strip())
    return None


def detect_statement_type(text: str) -> str | None:
    """Map a known Vietnamese heading to a chunk-level statement type."""
    heading = detect_heading(text)
    return heading.statement_type if heading else None
