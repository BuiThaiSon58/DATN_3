from __future__ import annotations

import sys
from pathlib import Path

import pytest


SCRIPTS = Path(__file__).resolve().parents[1] / "scripts" / "sgstr_relative"
sys.path.insert(0, str(SCRIPTS))

from src.sgstr.failure_taxonomy import (  # noqa: E402
    FAILURE_GROUPS,
    classify_failure_reason,
    summarize_failures,
)


def test_taxonomy_has_exactly_five_required_groups() -> None:
    assert FAILURE_GROUPS == (
        "UPSTREAM", "COLLECTION", "SCOPE", "SEMANTIC", "COMPLETION"
    )


@pytest.mark.parametrize(
    ("reason", "expected"),
    [
        ("E1_NOT_SUCCESSFUL", "UPSTREAM"),
        ("CUE_NOT_MATERIALIZED", "COLLECTION"),
        ("INCOMPLETE_PARENT_GROUP_COVERAGE", "SCOPE"),
        ("TEMPORAL_SEMANTICS_UNRESOLVED", "SEMANTIC"),
        ("RANGE_START_UNVERIFIED", "COMPLETION"),
    ],
)
def test_representative_reasons_are_mapped(reason: str, expected: str) -> None:
    assert classify_failure_reason(reason) == (expected, "MAPPED")


def test_unknown_reason_is_explicitly_unmapped() -> None:
    assert classify_failure_reason("NEW_UNKNOWN_REASON") == (None, "UNMAPPED")


@pytest.mark.parametrize(
    "reason",
    [
        "CHILD_HEADERS_NOT_ALIGNED",
        "COMPARATIVE_AS_OF_DATE_MISSING",
        "E1_NOT_SUCCESSFUL",
        "INCOMPLETE_PARENT_GROUP_COVERAGE",
        "NO_UNIQUE_ROW_MATCH",
        "RANGE_START_UNVERIFIED",
        "RELATIVE_HEADER_POINT_RANGE_SEMANTICS_CONFLICT",
        "RELATIVE_HEADER_PREVIOUS_PERIOD_UNDEFINED",
        "RELATIVE_HEADER_TABLE_INTERVAL_START_UNVERIFIED",
        "RELATIVE_PERIOD_RELATION_UNDEFINED",
        "TABLE_AS_OF_DATE_CONFLICT",
        "TABLE_AS_OF_DATE_MISSING",
        "TEMPORAL_HYPOTHESIS_INCOMPLETE",
        "TEMPORAL_SEMANTICS_UNRESOLVED",
    ],
)
def test_every_reason_observed_in_existing_inference_artifacts_is_mapped(reason: str) -> None:
    group, status = classify_failure_reason(reason)
    assert group in FAILURE_GROUPS
    assert status == "MAPPED"


def test_success_has_no_failure_group() -> None:
    assert classify_failure_reason(None) == (None, "NOT_APPLICABLE")


def test_summary_is_mutually_exclusive_and_retains_unmapped() -> None:
    summary = summarize_failures([
        ("R1", "E1_NOT_SUCCESSFUL"),
        ("R2", "RANGE_START_UNVERIFIED"),
        ("R3", "NEW_UNKNOWN_REASON"),
    ])
    assert summary["failed_record_count"] == 3
    assert sum(summary["failure_group_counts"].values()) == 2
    assert summary["unmapped_reason_codes"] == {"NEW_UNKNOWN_REASON": ["R3"]}


def test_summary_rejects_duplicate_record_counting() -> None:
    with pytest.raises(ValueError, match="Duplicate failure record"):
        summarize_failures([
            ("R1", "E1_NOT_SUCCESSFUL"),
            ("R1", "RANGE_START_UNVERIFIED"),
        ])
