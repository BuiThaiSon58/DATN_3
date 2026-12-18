"""Period keys shared by SG-STR checks and the decision module."""

from __future__ import annotations

from typing import Any

from src.parsing.evidence_period_parser import evidence_period_from_label
from src.utils.provenance_matching import period_key


def canonical_keys(periods: list[dict[str, Any]]) -> list[tuple[str, ...]]:
    keys = {period_key(period) for period in periods}
    return sorted(key for key in keys if key is not None)


def direct_child_range(header: dict[str, Any]) -> tuple[str, ...] | None:
    if header.get("period_type") not in {"QUARTER", "PERIOD_RANGE"}:
        return None
    label = str(header.get("normalized") or "")
    period = evidence_period_from_label(
        label,
        raw_text=str(header.get("raw") or label),
        role="TABLE_PERIOD",
        source="PDF_TABLE_CHILD_HEADER",
    ).to_dict()
    key = period_key(period)
    return key if key and key[0] == "RANGE" else None


def emitted_period_key(item: dict[str, Any]) -> tuple[str, ...] | None:
    period = item.get("period")
    return period_key(period) if period else None
