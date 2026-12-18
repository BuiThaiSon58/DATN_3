"""Selective row-level decisions for SG-STR."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from .hsv import c8_parent_group_coverage
from .period_keys import canonical_keys
from .tcc import c7_child_parent_conflict


def constraint_defaults(detail: str) -> dict[str, Any]:
    return {"passed": True, "reason": None, "details": detail}


def make_final_decision(
    candidate: dict[str, Any],
    e1: dict[str, Any] | None,
    e2: dict[str, Any] | None,
    *,
    hsv_check: Callable[[dict[str, Any]], dict[str, Any]] = c8_parent_group_coverage,
    tcc_check: Callable[[dict[str, Any]], dict[str, Any]] = c7_child_parent_conflict,
) -> dict[str, Any]:
    context = candidate.get("context") or {}
    original = canonical_keys(context.get("evidence_periods") or [])
    predicted = sorted(tuple(item) for item in (e2 or {}).get("canonical_period_keys") or [])
    c8 = {
        **constraint_defaults("NOT_APPLICABLE"),
        "status": "C8_NOT_APPLICABLE",
        "parent_group_checks": [],
    }
    c7 = constraint_defaults("NOT_APPLICABLE")
    if candidate.get("chunk_type") != "table_row":
        decision, reason = "SKIP", "UNSUPPORTED_NON_TABLE_CHUNK"
    elif e1 is None or e2 is None:
        decision, reason = "ABSTAIN", "MISSING_SOURCE_FILE_OR_PAGE"
    elif e1.get("status") != "PASS":
        decision, reason = "ABSTAIN", e1.get("failure_reason") or "E1_FAILED"
    elif e2.get("status") != "PASS" or not predicted:
        decision, reason = "ABSTAIN", e2.get("failure_reason") or "E2_EMPTY_RESULT"
    else:
        c8 = hsv_check(e2)
        if not c8["passed"]:
            c7 = {
                "passed": False,
                "reason": "NOT_EVALUATED_AFTER_C8_FAILURE",
                "details": "C8_PRECEDES_C7",
            }
            decision, reason = "ABSTAIN", str(c8["reason"])
        else:
            c7 = tcc_check(e2)
            if not c7["passed"]:
                decision, reason = "ABSTAIN", str(c7["reason"])
            elif predicted == original:
                decision, reason = "KEEP_VERIFIED", "SOURCE_PERIODS_AGREE_WITH_EXTRACTED"
            else:
                decision, reason = "RECONCILE", "SOURCE_PERIODS_DIFFER_FROM_EXTRACTED"
    final = predicted if decision == "RECONCILE" else original
    return {
        "chunk_id": str(candidate.get("chunk_id")),
        "document_id": candidate.get("document_id"),
        "source_file": candidate.get("source_file"),
        "source_page": (candidate.get("source_location") or {}).get("page"),
        "chunk_type": candidate.get("chunk_type"),
        "method_version": "SG_STR_C1_C8_FINAL_V1",
        "decision": decision,
        "reason": reason,
        "original_period_keys": original,
        "predicted_source_period_keys": predicted,
        "final_period_keys": final,
        "constraints": {"c8_parent_group_coverage": c8, "c7_child_parent_conflict": c7},
    }


def self_check_constraints() -> None:
    child_q2 = {
        "period_type": "QUARTER", "normalized": "2025-Q2",
        "raw": "Quy II nam 2025", "center_x": 100,
    }
    child_h1 = {
        "period_type": "PERIOD_RANGE", "normalized": "2025-H1",
        "raw": "6 thang dau nam 2025", "center_x": 200,
    }
    parent = {
        "semantic": "QUARTER", "quarter": 2, "raw": "Quy II",
        "left": 50, "right": 80, "top": 10, "bottom": 20,
        "expected_child_ordinals": [0, 1],
        "covered_column_ordinals": [0, 1],
        "expected_membership_source": "SYNTHETIC_VERIFIED_PARENT_GROUP",
        "expected_membership_verification_status": "VERIFIED",
    }
    q2_period = {"type": "RANGE", "start": "2025-04-01", "end": "2025-06-30"}
    mixed = {"alignment_evidence": [
        {"child_header": child_q2, "parent_header": parent, "period": q2_period},
        {"child_header": child_h1, "parent_header": parent, "period": q2_period},
    ]}
    assert c8_parent_group_coverage(mixed)["passed"] is False
    parent = dict(
        parent,
        expected_child_ordinals=[0],
        covered_column_ordinals=[0],
    )
    parent_2 = dict(
        parent,
        raw="Quy II group 2", left=150, right=180,
        expected_child_ordinals=[1], covered_column_ordinals=[1],
    )
    complete_but_conflicting = {"alignment_evidence": [
        {"child_header": child_q2, "parent_header": parent, "period": q2_period},
        {"child_header": child_h1, "parent_header": parent_2, "period": q2_period},
    ]}
    assert c8_parent_group_coverage(complete_but_conflicting)["passed"] is True
    assert c7_child_parent_conflict(complete_but_conflicting)["passed"] is False
