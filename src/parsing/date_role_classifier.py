"""Deterministic semantic roles for date/period mentions."""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass
from typing import Any

ALLOWED_EVIDENCE_ROLES = {"TABLE_PERIOD", "EVIDENCE_PERIOD", "COMPARATIVE_PERIOD"}
PERIOD_ROLES = {
    "TABLE_PERIOD", "EVIDENCE_PERIOD", "REPORTING_PERIOD", "COMPARATIVE_PERIOD",
    "DOCUMENT_PERIOD", "REGULATION_DATE", "DISCLOSURE_DATE", "SIGNING_DATE",
    "TRANSACTION_DATE", "OTHER_DATE", "UNKNOWN_DATE",
}
PERIOD_REJECTION_REASONS = {
    "REGULATION_CONTEXT", "DISCLOSURE_DATE", "SIGNING_DATE", "PAGE_HEADER",
    "PAGE_FOOTER", "DOCUMENT_PERIOD_ONLY", "AMBIGUOUS_DATE", "UNKNOWN_ROLE", "DUPLICATE",
}


@dataclass(frozen=True)
class PeriodCandidate:
    raw_text: str
    normalized_label: str | None
    type: str | None
    role: str
    source: str
    date: str | None = None
    start: str | None = None
    end: str | None = None
    bbox: dict[str, int] | None = None
    score: float | None = None
    rejection_reason: str | None = None

    @property
    def included(self) -> bool:
        return self.role in ALLOWED_EVIDENCE_ROLES

    def to_dict(self) -> dict[str, Any]:
        return {
            "raw": self.raw_text, "normalized_label": self.normalized_label,
            "type": self.type, "role": self.role, "source": self.source,
            "date": self.date, "start": self.start, "end": self.end,
            "bbox": self.bbox, "score": self.score, "included": self.included,
            "rejection_reason": self.rejection_reason,
        }


def fold_vietnamese(text: str) -> str:
    decomposed = unicodedata.normalize("NFD", text.casefold()).replace("đ", "d")
    return "".join(character for character in decomposed if not unicodedata.combining(character))


def classify_date_role(context: str, raw_text: str) -> tuple[str, str, str | None]:
    """Classify a date using explicit nearby semantics, favoring rejection."""
    normalized_context = re.sub(r"\s+", " ", context)
    position = normalized_context.casefold().find(re.sub(r"\s+", " ", raw_text).casefold())
    if position >= 0:
        normalized_context = normalized_context[max(0, position - 120):position + len(raw_text) + 120]
    folded = fold_vietnamese(normalized_context)
    if re.search(r"\b(thong tu|nghi dinh|quyet dinh|chuan muc|tt-btc)\b", folded):
        return "REGULATION_DATE", "LEGAL_HEADER", "REGULATION_CONTEXT"
    if re.search(r"\b(cong bo thong tin|ngay cong bo|phat hanh bao cao)\b", folded):
        return "DISCLOSURE_DATE", "DOCUMENT_HEADER", "DISCLOSURE_DATE"
    signing_markers = (
        r"\b(hung yen|ha noi|tp\.? ho chi minh|hai phong|da nang)\s*,?\s*ngay\b",
        r"\b(nguoi lap|ke toan truong|tong giam doc|giam doc|ky ten)\b",
    )
    if any(re.search(pattern, folded) for pattern in signing_markers):
        return "SIGNING_DATE", "DOCUMENT_FOOTER", "SIGNING_DATE"
    if re.search(r"\b(ngay giao dich|ngay hoa don|ngay thanh toan|ngay mua|ngay ban)\b", folded):
        return "TRANSACTION_DATE", "ROW_TEXT", "UNKNOWN_ROLE"
    if (re.search(r"\b(giai doan|cho ky|ky hoat dong)\b", folded)
            and re.search(r"\btu ngay\b", folded)
            and re.search(r"\b(den|toi) ngay\b", folded)):
        return "DOCUMENT_PERIOD", "DOCUMENT_HEADER", "DOCUMENT_PERIOD_ONLY"
    if re.search(r"\b(tai ngay|trong quy|trong 6 thang|so voi)\b", folded):
        role = "COMPARATIVE_PERIOD" if "so voi" in folded else "EVIDENCE_PERIOD"
        return role, "PARAGRAPH_TEXT", None
    return "OTHER_DATE", "PARAGRAPH_TEXT", "UNKNOWN_ROLE"
