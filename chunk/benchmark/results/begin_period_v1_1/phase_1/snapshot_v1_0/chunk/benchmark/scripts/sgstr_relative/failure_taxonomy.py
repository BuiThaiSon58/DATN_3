"""Central failure taxonomy for SG-STR diagnostics.

This module is deliberately inference-blind and Gold-blind.  It maps an
already emitted detailed reason code to one of five reporting groups; it does
not create, replace, or reinterpret resolver decisions.
"""

from __future__ import annotations

from collections import Counter, defaultdict
from typing import Iterable


FAILURE_GROUPS = ("UPSTREAM", "COLLECTION", "SCOPE", "SEMANTIC", "COMPLETION")

# Keep detailed reason codes stable.  Several entries are compatibility codes
# emitted by earlier SG-STR runs or referenced by tests/audits.
FAILURE_REASON_TO_GROUP: dict[str, str] = {
    # E1 and value-column-header alignment.
    "E1_NOT_SUCCESSFUL": "UPSTREAM",
    "E1_FAILED": "UPSTREAM",
    "NO_UNIQUE_ROW_MATCH": "UPSTREAM",
    "TABLE_REGION_NOT_LOCALIZED": "UPSTREAM",
    "CHILD_HEADERS_NOT_ALIGNED": "UPSTREAM",
    "PARENT_ASSIGNMENT_AMBIGUOUS": "UPSTREAM",
    "MISSING_SOURCE_FILE_OR_PAGE": "UPSTREAM",

    # Evidence exists as text/date material but was not collected/materialized.
    "CUE_NOT_MATERIALIZED": "COLLECTION",
    "OCR_CUE_UNRECOGNIZED": "COLLECTION",
    "OCR_DATE_TOKEN_INVALID": "COLLECTION",
    "ABSOLUTE_DATE_NOT_NORMALIZED": "COLLECTION",

    # Evidence was collected but its applicable source scope is not verified.
    "DURATION_CUE_SCOPE_UNVERIFIED": "SCOPE",
    "SNAPSHOT_CUE_SCOPE_UNVERIFIED": "SCOPE",
    "SOURCE_SCOPE_UNVERIFIED": "SCOPE",
    "SNAPSHOT_DATE_SCOPE_AMBIGUOUS": "SCOPE",
    "INCOMPLETE_PARENT_GROUP_COVERAGE": "SCOPE",
    "CHILD_PARENT_PERIOD_CONFLICT": "SCOPE",
    "RELATIVE_PERIOD_TABLE_SCOPE_UNVERIFIED": "SCOPE",

    # POINT/RANGE meaning is unresolved or conflicting.
    "TEMPORAL_SEMANTICS_UNRESOLVED": "SEMANTIC",
    # Compatibility convention only: this aggregate legacy code is not a
    # reliable root-cause diagnosis and must not be used as one.
    "TEMPORAL_HYPOTHESIS_INCOMPLETE": "SEMANTIC",
    "POINT_RANGE_SEMANTICS_CONFLICT": "SEMANTIC",
    "RELATIVE_HEADER_POINT_RANGE_SEMANTICS_CONFLICT": "SEMANTIC",
    "ROW_TEMPORAL_SEMANTIC_CONFLICT": "SEMANTIC",
    "ABSOLUTE_DATE_SEMANTIC_UNRESOLVED": "SEMANTIC",
    "ABSOLUTE_DATE_DURATION_RANGE_REQUIRED": "SEMANTIC",
    "TABLE_AS_OF_DATE_CONFLICT": "SEMANTIC",
    "RELATIVE_HEADER_COMPARATIVE_DATE_AMBIGUOUS": "SEMANTIC",
    "RELATIVE_HEADER_YEAR_SHIFT_AMBIGUOUS": "SEMANTIC",
    "RELATIVE_HEADER_DURATION_MISMATCH": "SEMANTIC",
    "RELATIVE_HEADER_SEMANTIC_UNSUPPORTED": "SEMANTIC",
    "AMBIGUOUS_SOURCE_DATES": "SEMANTIC",

    # Semantics are known, but a complete canonical period cannot be built.
    "RELATIVE_PERIOD_RELATION_UNDEFINED": "COMPLETION",
    "RELATIVE_HEADER_PREVIOUS_PERIOD_UNDEFINED": "COMPLETION",
    "RANGE_START_UNVERIFIED": "COMPLETION",
    "RELATIVE_HEADER_TABLE_INTERVAL_START_UNVERIFIED": "COMPLETION",
    "RANGE_START_END_ORDER_INVALID": "COMPLETION",
    "COMPARATIVE_AS_OF_DATE_MISSING": "COMPLETION",
    "TABLE_AS_OF_DATE_MISSING": "COMPLETION",
    "HEADER_CONTEXT_INCOMPLETE": "COMPLETION",
    "RELATIVE_HEADER_REPORTING_CONTEXT_MISSING": "COMPLETION",
    "RELATIVE_HEADER_REPORTING_CONTEXT_INVALID": "COMPLETION",
    "RELATIVE_HEADER_NON_CALENDAR_FISCAL_START_UNVERIFIED": "COMPLETION",
    "RELATIVE_HEADER_NON_CALENDAR_FISCAL_END_UNVERIFIED": "COMPLETION",
    "RELATIVE_HEADER_FISCAL_CALENDAR_UNVERIFIED": "COMPLETION",
    "E2_EMPTY_RESULT": "COMPLETION",
}


def classify_failure_reason(reason: object) -> tuple[str | None, str]:
    """Return ``(failure_group, mapping_status)`` without guessing unknowns."""
    if reason is None or str(reason).strip() in {"", "None"}:
        return None, "NOT_APPLICABLE"
    code = str(reason).strip()
    group = FAILURE_REASON_TO_GROUP.get(code)
    if group is None:
        return None, "UNMAPPED"
    return group, "MAPPED"


def summarize_failures(rows: Iterable[tuple[str, object]]) -> dict:
    """Summarize mutually exclusive records while retaining reason drill-down."""
    group_counts: Counter[str] = Counter()
    reason_counts: Counter[str] = Counter()
    records_by_group: dict[str, list[str]] = defaultdict(list)
    unmapped: dict[str, list[str]] = defaultdict(list)
    seen: set[str] = set()
    for record_id, reason in rows:
        if record_id in seen:
            raise ValueError(f"Duplicate failure record: {record_id}")
        seen.add(record_id)
        code = str(reason)
        group, status = classify_failure_reason(reason)
        reason_counts[code] += 1
        if status == "MAPPED" and group is not None:
            group_counts[group] += 1
            records_by_group[group].append(record_id)
        elif status == "UNMAPPED":
            unmapped[code].append(record_id)
    return {
        "failure_group_counts": {name: group_counts.get(name, 0) for name in FAILURE_GROUPS},
        "failure_reason_counts": dict(sorted(reason_counts.items())),
        "record_ids_by_failure_group": {
            name: sorted(records_by_group.get(name, [])) for name in FAILURE_GROUPS
        },
        "unmapped_reason_codes": {
            code: sorted(record_ids) for code, record_ids in sorted(unmapped.items())
        },
        "failed_record_count": len(seen),
    }
