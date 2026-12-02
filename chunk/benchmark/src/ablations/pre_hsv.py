"""Frozen pre-HSV scope contract used by the ablation and baselines."""


def c8_pre_verified_membership_contract(legacy, e2: dict) -> dict:
    """Ablation frozen before independent parent-membership verification.

    This is the exact pre-final-C8 decision rule retained for the planned
    ablation. It checks assigned-parent contiguity and mixed child/parent
    agreement, but it does not require an independently verified expected
    parent-group membership.
    """
    evidence = e2.get("alignment_evidence") or []
    if not evidence or not any(item.get("parent_header") for item in evidence):
        return {"passed": True, "reason": None, "details": "NO_PARENT_USED"}
    signatures = [legacy.parent_signature(item.get("parent_header")) for item in evidence]
    if any(signature is None for signature in signatures):
        return {
            "passed": False,
            "reason": "INCOMPLETE_PARENT_GROUP_COVERAGE",
            "details": "SOME_CHILD_COLUMNS_HAVE_NO_PARENT_ASSIGNMENT",
        }
    positions = {}
    for index, signature in enumerate(signatures):
        positions.setdefault(signature, []).append(index)
    for indices in positions.values():
        if indices != list(range(min(indices), max(indices) + 1)):
            return {
                "passed": False,
                "reason": "INCOMPLETE_PARENT_GROUP_COVERAGE",
                "details": "PARENT_GROUP_IS_NOT_CONTIGUOUS",
            }
    if len(positions) == 1 and len(evidence) > 1:
        relations = []
        for item in evidence:
            direct = legacy.direct_child_range(item.get("child_header") or {})
            emitted = legacy.emitted_period_key(item)
            relations.append(None if direct is None else direct == emitted)
        explicit = [relation for relation in relations if relation is not None]
        if explicit and any(explicit) and not all(explicit):
            return {
                "passed": False,
                "reason": "INCOMPLETE_PARENT_GROUP_COVERAGE",
                "details": "SINGLE_PARENT_PARTLY_MATCHES_MULTIPLE_EXPLICIT_CHILD_GROUPS",
                "direct_parent_agreement_by_column": relations,
            }
    return {
        "passed": True,
        "reason": None,
        "details": "ALL_ASSIGNED_PARENT_GROUPS_ARE_CONTIGUOUS_AND_COMPLETE",
        "parent_group_count": len(positions),
    }
