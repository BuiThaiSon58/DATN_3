from __future__ import annotations

import importlib.util
from pathlib import Path


RUNNER = Path(__file__).resolve().parents[1] / "scripts" / "sgstr_relative" / "run_relative_sgstr.py"
SPEC = importlib.util.spec_from_file_location("relative_sgstr_resolver_test", RUNNER)
assert SPEC is not None and SPEC.loader is not None
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


def header(semantic: str) -> dict:
    return {
        "raw": semantic,
        "normalized": f"RELATIVE:{semantic}",
        "period_type": "RELATIVE",
        "relative_semantic": semantic,
    }


H1 = {"start": "2026-01-01", "end": "2026-06-30"}
Q2 = {"start": "2026-04-01", "end": "2026-06-30"}


def test_end_period_is_resolved_in_sgstr_not_chunking() -> None:
    period, status = MODULE.resolve_relative_period(header("END_PERIOD"), H1, "BALANCE_SHEET")
    assert status == "RESOLVED"
    assert period["type"] == "POINT_IN_TIME"
    assert period["date"] == "2026-06-30"
    assert period["resolution_rule"] == "R1_END_OF_REPORTING_PERIOD"


def test_begin_year_uses_fiscal_year_not_quarter_start() -> None:
    period, status = MODULE.resolve_relative_period(header("BEGIN_YEAR"), H1, "BALANCE_SHEET")
    assert status == "RESOLVED" and period["date"] == "2026-01-01"
    period, status = MODULE.resolve_relative_period(header("BEGIN_YEAR"), Q2, "BALANCE_SHEET")
    assert status == "RESOLVED" and period["date"] == "2026-01-01"
    verified = {**Q2, "fiscal_year_start": "2025-07-01", "fiscal_year_calendar": False}
    period, status = MODULE.resolve_relative_period(header("BEGIN_YEAR"), verified, "BALANCE_SHEET")
    assert status == "RESOLVED" and period["date"] == "2025-07-01"


def test_begin_year_prefers_pdf_verified_comparative_date() -> None:
    verified = {
        **Q2,
        "opening_balance_date": "2025-12-31",
        "opening_balance_source": {
            "source": "COMPARATIVE_BALANCE_NOTE",
            "source_page": 34,
        },
    }
    period, status = MODULE.resolve_relative_period(
        header("BEGIN_YEAR"), verified, "BALANCE_SHEET",
    )
    assert status == "RESOLVED"
    assert period["date"] == "2025-12-31"
    assert period["resolution_rule"] == "R2_VERIFIED_COMPARATIVE_AS_OF_DATE"


def test_begin_year_abstains_on_ambiguous_pdf_comparative_dates() -> None:
    ambiguous = {**Q2, "opening_balance_status": "AMBIGUOUS_SOURCE_DATES"}
    period, status = MODULE.resolve_relative_period(
        header("BEGIN_YEAR"), ambiguous, "BALANCE_SHEET",
    )
    assert period is None
    assert status == "RELATIVE_HEADER_COMPARATIVE_DATE_AMBIGUOUS"


def test_prior_year_end_uses_calendar_or_verified_fiscal_boundary() -> None:
    period, status = MODULE.resolve_relative_period(header("PRIOR_YEAR_END"), Q2, "BALANCE_SHEET")
    assert status == "RESOLVED" and period["date"] == "2025-12-31"
    verified = {**Q2, "fiscal_year_start": "2025-07-01", "fiscal_year_calendar": False}
    period, status = MODULE.resolve_relative_period(header("PRIOR_YEAR_END"), verified, "BALANCE_SHEET")
    assert status == "RESOLVED" and period["date"] == "2025-06-30"


def test_begin_and_previous_period_abstain_when_relation_is_not_source_defined() -> None:
    assert MODULE.resolve_relative_period(header("BEGIN_PERIOD"), Q2, "BALANCE_SHEET")[0] is None
    assert MODULE.resolve_relative_period(header("PREVIOUS_PERIOD"), H1, "INCOME_STATEMENT")[0] is None


def test_flow_current_and_prior_period_ranges_are_distinct() -> None:
    scoped = {
        "source_statement_section": "INCOME_STATEMENT",
        "table_period_context": {
            "start": H1["start"], "end": H1["end"],
            "scope_status": "VERIFIED", "pair_complete": True,
            "duration_compatible": True,
        },
    }
    current, _ = MODULE.resolve_relative_period(
        header("CURRENT_PERIOD"), H1, "INCOME_STATEMENT", scoped,
    )
    prior, _ = MODULE.resolve_relative_period(
        header("SAME_PERIOD_PREVIOUS_YEAR"), H1, "INCOME_STATEMENT",
    )
    assert (current["start"], current["end"]) == ("2026-01-01", "2026-06-30")
    assert (prior["start"], prior["end"]) == ("2025-01-01", "2025-06-30")
