"""Header Scope Validation (C8) for SG-STR."""

from __future__ import annotations

from typing import Any

from .period_keys import direct_child_range, emitted_period_key


def parent_signature(parent: dict[str, Any] | None) -> tuple[Any, ...] | None:
    if not parent:
        return None
    return tuple(parent.get(key) for key in (
        "semantic", "quarter", "raw", "left", "right", "top", "bottom"
    ))


def c8_parent_group_coverage(e2: dict[str, Any]) -> dict[str, Any]:
    evidence = e2.get("alignment_evidence") or []
    if not evidence or not any(item.get("parent_header") for item in evidence):
        return {
            "passed": True, "status": "C8_NOT_APPLICABLE",
            "reason": None, "details": "NO_PARENT_DERIVED_PERIOD_USED",
            "parent_group_checks": [],
        }
    explicit_dependency_flags = [
        item.get("parent_membership_required")
        for item in evidence if item.get("parent_header")
    ]
    if explicit_dependency_flags and all(flag is False for flag in explicit_dependency_flags):
        return {
            "passed": True, "status": "C8_NOT_APPLICABLE",
            "reason": None, "details": "ALL_PERIODS_HAVE_INDEPENDENT_DIRECT_CHILD_EVIDENCE",
            "parent_group_checks": [],
        }
    signatures = [parent_signature(item.get("parent_header")) for item in evidence]
    scoped_membership_available = any(
        (item.get("parent_header") or {}).get(
            "expected_membership_verification_status"
        ) is not None
        or (item.get("parent_header") or {}).get("expected_child_ordinals") is not None
        for item in evidence
    )
    if any(signature is None for signature in signatures) and not scoped_membership_available:
        return {
            "passed": False,
            "status": "C8_BLOCKED",
            "reason": "INCOMPLETE_PARENT_GROUP_COVERAGE",
            "details": "SOME_CHILD_COLUMNS_HAVE_NO_PARENT_ASSIGNMENT",
            "parent_group_checks": [],
        }
    positions: dict[tuple[Any, ...], list[int]] = {}
    for index, signature in enumerate(signatures):
        if signature is None:
            child = evidence[index].get("child_header") or {}
            if not (
                evidence[index].get("period")
                and child.get("bbox")
                and (child.get("normalized") or child.get("relative_semantic"))
            ):
                return {
                    "passed": False,
                    "status": "C8_BLOCKED",
                    "reason": "INCOMPLETE_PARENT_GROUP_COVERAGE",
                    "details": "UNPARENTED_COLUMN_HAS_NO_COMPLETE_DIRECT_CHILD_HEADER",
                    "column_index": index,
                    "parent_group_checks": [],
                }
            continue
        positions.setdefault(signature, []).append(index)
    membership_checks = []
    for signature, indices in positions.items():
        parent = evidence[indices[0]].get("parent_header") or {}
        dependency_required = any(
            evidence[index].get("parent_membership_required") is not False
            for index in indices
        )
        if not dependency_required:
            continue
        expected_raw = parent.get("expected_child_ordinals")
        covered_raw = parent.get("covered_column_ordinals")
        verification_status = parent.get("expected_membership_verification_status")
        # Backward-compatible fixtures with an explicit expected set are
        # treated as verified. New inference producers must emit the status.
        if verification_status is None and expected_raw is not None:
            verification_status = "VERIFIED"
        assigned = sorted(indices)
        assigned_path_ids = sorted({
            str(evidence[index].get("header_path_id"))
            for index in indices if evidence[index].get("header_path_id")
        })
        if verification_status != "VERIFIED" or expected_raw is None:
            check = {
                "parent_signature": list(signature),
                "expected_membership": {
                    "ordinals": None,
                    "source": parent.get("expected_membership_source"),
                    "evidence_ids": parent.get("expected_membership_evidence_ids") or [],
                    "verification_status": verification_status or "UNVERIFIED",
                },
                "observed_coverage": {
                    "ordinals": sorted({int(value) for value in (covered_raw or [])}),
                    "evidence_ids": parent.get("coverage_evidence_ids") or [],
                },
                "assigned_membership": {
                    "ordinals": assigned,
                    "header_path_ids": assigned_path_ids,
                },
                "c8_status": "C8_UNVERIFIED",
            }
            membership_checks.append(check)
            return {
                "passed": False,
                "status": "C8_UNVERIFIED",
                "reason": "INCOMPLETE_PARENT_GROUP_COVERAGE",
                "details": "EXPECTED_PARENT_MEMBERSHIP_UNVERIFIED",
                "parent_group_checks": membership_checks,
                "membership_checks": membership_checks,
            }
        expected = sorted({int(value) for value in expected_raw})
        covered = sorted({int(value) for value in (covered_raw or [])})
        check = {
            "parent_signature": list(signature),
            "expected_membership": {
                "ordinals": expected,
                "source": parent.get("expected_membership_source"),
                "evidence_ids": parent.get("expected_membership_evidence_ids") or [],
                "verification_status": "VERIFIED",
            },
            "observed_coverage": {
                "ordinals": covered,
                "evidence_ids": parent.get("coverage_evidence_ids") or [],
            },
            "assigned_membership": {
                "ordinals": assigned,
                "header_path_ids": assigned_path_ids,
            },
            "c8_status": "C8_PASSED" if expected == covered == assigned else "C8_BLOCKED",
        }
        membership_checks.append(check)
        if not expected or expected != covered or expected != assigned:
            return {
                "passed": False,
                "status": "C8_BLOCKED",
                "reason": "INCOMPLETE_PARENT_GROUP_COVERAGE",
                "details": "PARENT_EXPECTED_COVERED_ASSIGNED_MEMBERSHIP_MISMATCH",
                "parent_group_checks": membership_checks,
                "membership_checks": membership_checks,
            }
    for indices in positions.values():
        if indices != list(range(min(indices), max(indices) + 1)):
            return {
                "passed": False,
                "status": "C8_BLOCKED",
                "reason": "INCOMPLETE_PARENT_GROUP_COVERAGE",
                "details": "PARENT_GROUP_IS_NOT_CONTIGUOUS",
                "parent_group_checks": membership_checks,
            }
    if len(positions) == 1 and len(evidence) > 1:
        relations = []
        for item in evidence:
            direct = direct_child_range(item.get("child_header") or {})
            emitted = emitted_period_key(item)
            relations.append(None if direct is None else direct == emitted)
        explicit = [relation for relation in relations if relation is not None]
        if explicit and any(explicit) and not all(explicit):
            return {
                "passed": False,
                "status": "C8_BLOCKED",
                "reason": "INCOMPLETE_PARENT_GROUP_COVERAGE",
                "details": "SINGLE_PARENT_PARTLY_MATCHES_MULTIPLE_EXPLICIT_CHILD_GROUPS",
                "direct_parent_agreement_by_column": relations,
                "parent_group_checks": membership_checks,
            }
    return {
        "passed": True,
        "status": "C8_PASSED" if membership_checks else "C8_NOT_APPLICABLE",
        "reason": None,
        "details": (
            "ALL_REQUIRED_PARENT_GROUP_MEMBERSHIPS_ARE_VERIFIED_AND_COMPLETE"
            if membership_checks else "NO_PARENT_DERIVED_PERIOD_REQUIRES_MEMBERSHIP_CHECK"
        ),
        "parent_group_count": len(positions),
        "parent_group_checks": membership_checks,
        "membership_checks": membership_checks,
    }
