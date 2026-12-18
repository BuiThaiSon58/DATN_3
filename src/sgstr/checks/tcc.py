"""Temporal Conflict Checking (C7) for SG-STR."""

from __future__ import annotations

from typing import Any

from .period_keys import direct_child_range, emitted_period_key


def strong_parent_scope_evidence(item: dict[str, Any]) -> bool:
    parent = item.get("parent_header") or {}
    child = item.get("child_header") or {}
    scope = parent.get("scope_bbox") or {}
    if parent.get("scope_verified") is not True:
        return False
    if parent.get("scope_source") not in {
        "PDF_RULED_CELL_GEOMETRY", "PDF_MERGED_CELL_GEOMETRY"
    }:
        return False
    if scope.get("left") is None or scope.get("right") is None:
        return False
    center = child.get("center_x")
    if center is None:
        box = child.get("bbox") or {}
        if box.get("left") is None or box.get("right") is None:
            return False
        center = (float(box["left"]) + float(box["right"])) / 2
    return float(scope["left"]) <= float(center) <= float(scope["right"])


def c7_child_parent_conflict(e2: dict[str, Any]) -> dict[str, Any]:
    conflicts = []
    for index, item in enumerate(e2.get("alignment_evidence") or []):
        if not item.get("parent_header"):
            continue
        direct = direct_child_range(item.get("child_header") or {})
        emitted = emitted_period_key(item)
        if direct is None or emitted is None or direct == emitted:
            continue
        strong_scope = strong_parent_scope_evidence(item)
        conflicts.append({
            "column_index": index,
            "child_header": item.get("child_header"),
            "parent_header": item.get("parent_header"),
            "direct_child_period_key": direct,
            "parent_derived_period_key": emitted,
            "strong_parent_scope_evidence": strong_scope,
        })
    if any(not item["strong_parent_scope_evidence"] for item in conflicts):
        return {
            "passed": False,
            "reason": "CHILD_PARENT_PERIOD_CONFLICT",
            "details": "EXPLICIT_CHILD_RANGE_CONFLICT_WITHOUT_VERIFIED_PARENT_SCOPE",
            "conflicts": conflicts,
        }
    return {
        "passed": True,
        "reason": None,
        "details": "NO_UNSUPPORTED_EXPLICIT_CHILD_RANGE_OVERRIDE",
        "conflicts": conflicts,
    }
