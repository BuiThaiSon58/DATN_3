from __future__ import annotations

import importlib.util
from pathlib import Path
from types import SimpleNamespace


RUNNER = Path(__file__).resolve().parents[1] / "scripts" / "sgstr_relative" / "run_relative_sgstr.py"
SPEC = importlib.util.spec_from_file_location("e2_scoped_temporal_resolver_test", RUNNER)
assert SPEC is not None and SPEC.loader is not None
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


def relative(semantic: str) -> dict:
    return {
        "raw": semantic,
        "normalized": f"RELATIVE:{semantic}",
        "period_type": "RELATIVE",
        "relative_semantic": semantic,
    }


DETAIL = {"start": "2026-04-01", "end": "2026-06-30", "year": 2026}


def context(section: str | None = "FINANCIAL_POSITION", dates: list[str] | None = None) -> dict:
    return {
        "source_statement_section": section,
        "page_as_of_dates": [
            {"date": value, "semantic_role": "TABLE_AS_OF_DATE"}
            for value in (dates or [])
        ],
    }


def relative_pair_context(
    *, section: str = "INCOME_STATEMENT", start: str = "2026-04-01",
    end: str = "2026-06-30", verified: bool = True,
    duration_compatible: bool = True,
) -> dict:
    base = context(section)
    base.update({
        "strict_relative_relation": True,
        "sibling_relative_semantics": ["CURRENT_PERIOD", "PREVIOUS_PERIOD"],
        "current_header_path": {
            "path_id": "table_header_path_1",
            "relationship_status": "VERIFIED" if verified else "UNVERIFIED",
        },
        "table_period_context": {
            "start": start,
            "end": end,
            "scope_status": "VERIFIED" if verified else "UNVERIFIED",
            "pair_complete": verified,
            "duration_compatible": duration_compatible,
        },
    })
    return base


def test_end_period_accepts_unique_explicit_table_date() -> None:
    period, status = MODULE.resolve_relative_period(
        relative("END_PERIOD"), DETAIL, None, context(dates=["2025-03-31"]),
    )
    assert status == "RESOLVED"
    assert period["date"] == "2025-03-31"
    assert period["resolution_rule"] == "R1_EXPLICIT_TABLE_AS_OF_DATE"


def test_end_period_uses_report_end_only_for_verified_snapshot_scope() -> None:
    period, status = MODULE.resolve_relative_period(
        relative("END_PERIOD"), DETAIL, "CASH_FLOW", context(),
    )
    assert status == "RESOLVED" and period["date"] == "2026-06-30"
    assert period["resolution_rule"] == "R1_SCOPED_REPORTING_END"


def test_end_period_does_not_use_unscoped_report_end() -> None:
    period, status = MODULE.resolve_relative_period(
        relative("END_PERIOD"), DETAIL, "BALANCE_SHEET", context(section=None),
    )
    assert period is None and status == "TABLE_AS_OF_DATE_MISSING"


def test_multiple_local_as_of_dates_are_a_conflict() -> None:
    period, status = MODULE.resolve_relative_period(
        relative("END_PERIOD"), DETAIL, None,
        context(dates=["2025-03-31", "2024-12-31"]),
    )
    assert period is None and status == "TABLE_AS_OF_DATE_CONFLICT"


def test_report_end_match_resolves_multiple_page_dates_in_snapshot_scope() -> None:
    period, status = MODULE.resolve_relative_period(
        relative("END_PERIOD"), DETAIL, None,
        context(dates=["2026-06-30", "2026-01-01"]),
    )
    assert status == "RESOLVED" and period["date"] == "2026-06-30"
    assert period["temporal_evidence"][0]["non_applicable_status"] == "DOCUMENT_DATE_NOT_APPLICABLE_TO_TABLE"


def test_begin_period_uses_statement_scoped_comparative_date() -> None:
    detail = {
        **DETAIL,
        "temporal_evidence_candidates": [{
            "date": "2025-12-31",
            "semantic_role": "COMPARATIVE_AS_OF_DATE",
            "source_level": "DOCUMENT_NOTE",
            "scope_status": "STATEMENT_SCOPED",
            "applies_to_statement_section": "FINANCIAL_POSITION",
        }],
    }
    period, status = MODULE.resolve_relative_period(
        relative("BEGIN_PERIOD"), detail, None, context(),
    )
    assert status == "RESOLVED" and period["date"] == "2025-12-31"


def test_begin_period_never_uses_quarter_start_without_source() -> None:
    period, status = MODULE.resolve_relative_period(
        relative("BEGIN_PERIOD"), DETAIL, None, context(section=None),
    )
    assert period is None and status == "SNAPSHOT_DATE_SCOPE_AMBIGUOUS"


def test_begin_period_uses_prior_year_end_for_verified_snapshot_with_local_date() -> None:
    period, status = MODULE.resolve_relative_period(
        relative("BEGIN_PERIOD"), DETAIL, None,
        context("FINANCIAL_POSITION", ["2025-03-31"]),
    )
    assert status == "RESOLVED"
    assert period["date"] == "2024-12-31"
    assert period["date"] != DETAIL["start"]


def test_begin_period_requires_snapshot_scope() -> None:
    detail = {**DETAIL, "opening_balance_date": "2025-12-31"}
    period, status = MODULE.resolve_relative_period(
        relative("BEGIN_PERIOD"), detail, None, context("CASH_FLOW"),
    )
    assert period is None and status == "SNAPSHOT_DATE_SCOPE_AMBIGUOUS"


def test_extracted_statement_type_does_not_override_source_section() -> None:
    period, status = MODULE.resolve_relative_period(
        relative("END_PERIOD"), DETAIL, "CASH_FLOW", context("FINANCIAL_POSITION"),
    )
    assert status == "RESOLVED" and period["type"] == "POINT_IN_TIME"


def test_snapshot_header_pair_is_source_scoped_without_repeated_statement_title() -> None:
    section, trace = MODULE._source_statement_section("THUYẾT MINH", {
        "period_candidates": [relative("END_PERIOD"), relative("BEGIN_YEAR")],
    })
    assert section == "FINANCIAL_POSITION"
    assert trace["scope_resolution_rule"] == "SOURCE_SNAPSHOT_HEADER_PAIR"


def test_current_period_remains_range_for_flow_statement() -> None:
    period, status = MODULE.resolve_relative_period(
        relative("CURRENT_PERIOD"), DETAIL, "INCOME_STATEMENT", relative_pair_context(),
    )
    assert status == "RESOLVED"
    assert (period["start"], period["end"]) == ("2026-04-01", "2026-06-30")


def test_current_period_ignores_unverified_extracted_statement_type() -> None:
    period, status = MODULE.resolve_relative_period(
        relative("CURRENT_PERIOD"), DETAIL, "BALANCE_SHEET", relative_pair_context(),
    )
    assert status == "RESOLVED"
    assert period["type"] == "RANGE"


def test_previous_period_remains_selective_abstain() -> None:
    period, status = MODULE.resolve_relative_period(
        relative("PREVIOUS_PERIOD"), DETAIL, None, context("INCOME_STATEMENT"),
    )
    assert period is None and status == "RELATIVE_PERIOD_RELATION_UNDEFINED"


def test_previous_period_resolves_only_with_verified_current_sibling_path() -> None:
    scoped = relative_pair_context()
    period, status = MODULE.resolve_relative_period(
        relative("PREVIOUS_PERIOD"), DETAIL, None, scoped,
    )
    assert status == "RESOLVED"
    assert (period["start"], period["end"]) == ("2025-04-01", "2025-06-30")
    assert period["resolution_rule"] == "R9_VERIFIED_CURRENT_PREVIOUS_PERIOD_RELATION"


def test_previous_period_rejects_verified_pair_in_snapshot_statement() -> None:
    scoped = relative_pair_context(section="FINANCIAL_POSITION")
    period, status = MODULE.resolve_relative_period(
        relative("PREVIOUS_PERIOD"), DETAIL, None, scoped,
    )
    assert period is None and status == "RELATIVE_PERIOD_RELATION_UNDEFINED"


def test_previous_period_q2_preserves_calendar_interval() -> None:
    scoped = relative_pair_context(start="2026-04-01", end="2026-06-30")
    period, status = MODULE.resolve_relative_period(
        relative("PREVIOUS_PERIOD"), DETAIL, None, scoped,
    )
    assert status == "RESOLVED"
    assert (period["start"], period["end"]) == ("2025-04-01", "2025-06-30")


def test_previous_period_ytd_preserves_calendar_interval() -> None:
    detail = {"start": "2026-01-01", "end": "2026-09-30", "year": 2026}
    scoped = relative_pair_context(start="2026-01-01", end="2026-09-30")
    period, status = MODULE.resolve_relative_period(relative("PREVIOUS_PERIOD"), detail, None, scoped)
    assert status == "RESOLVED"
    assert (period["start"], period["end"]) == ("2025-01-01", "2025-09-30")


def test_previous_period_supports_verified_non_january_fiscal_year() -> None:
    detail = {
        "start": "2026-01-01", "end": "2026-06-30", "year": 2026,
        "fiscal_year_calendar": False, "fiscal_year_start": "2025-07-01",
    }
    scoped = relative_pair_context(start="2026-01-01", end="2026-06-30")
    period, status = MODULE.resolve_relative_period(relative("PREVIOUS_PERIOD"), detail, None, scoped)
    assert status == "RESOLVED"
    assert (period["start"], period["end"]) == ("2025-01-01", "2025-06-30")


def test_previous_period_handles_leap_year_as_calendar_mapping() -> None:
    detail = {"start": "2024-01-01", "end": "2024-02-29", "year": 2024}
    scoped = relative_pair_context(start="2024-01-01", end="2024-02-29")
    period, status = MODULE.resolve_relative_period(relative("PREVIOUS_PERIOD"), detail, None, scoped)
    assert status == "RESOLVED"
    assert (period["start"], period["end"]) == ("2023-01-01", "2023-02-28")


def test_previous_period_rejects_duration_mismatch() -> None:
    scoped = relative_pair_context(duration_compatible=False)
    period, status = MODULE.resolve_relative_period(relative("PREVIOUS_PERIOD"), DETAIL, None, scoped)
    assert period is None and status == "RELATIVE_PERIOD_RELATION_UNDEFINED"


def test_previous_period_rejects_incomplete_parent_path() -> None:
    scoped = relative_pair_context(verified=False)
    period, status = MODULE.resolve_relative_period(relative("PREVIOUS_PERIOD"), DETAIL, None, scoped)
    assert period is None and status == "RELATIVE_PERIOD_RELATION_UNDEFINED"


def test_table_period_overrides_different_document_period_after_scope_verification() -> None:
    document_detail = {"start": "2026-01-01", "end": "2026-06-30", "year": 2026}
    scoped = relative_pair_context(start="2026-04-01", end="2026-06-30")
    period, status = MODULE.resolve_relative_period(
        relative("PREVIOUS_PERIOD"), document_detail, None, scoped,
    )
    assert status == "RESOLVED"
    assert (period["start"], period["end"]) == ("2025-04-01", "2025-06-30")


def test_scoped_header_composition_requires_parent_column_coverage() -> None:
    region = {
        "bbox": {"left": 0, "top": 100, "right": 600, "bottom": 500},
        "period_candidates": [absolute("2026-06-30"), absolute("2025-06-30")],
    }
    parents = [{
        "raw_text": "Kỳ 6 tháng kết thúc ngày",
        "bbox": {"left": 80, "top": 60, "right": 500, "bottom": 90},
        "semantic": "DURATION",
        "scope_verified": True,
        "scope_rule": "TEST_GEOMETRY",
        "covered_column_ordinals": [0, 1],
    }] * 2
    paths = MODULE._compose_scoped_header_paths(
        region["period_candidates"], parents, region,
    )
    assert all(path["relationship_status"] == "VERIFIED" for path in paths)
    broken = [dict(parents[0]), dict(parents[1])]
    broken[1]["covered_column_ordinals"] = [0]
    paths = MODULE._compose_scoped_header_paths(
        region["period_candidates"], broken, region,
    )
    assert paths[1]["relationship_status"] == "UNVERIFIED"


class Legacy:
    @staticmethod
    def period_key(period: dict) -> str:
        return period.get("date") or f"{period.get('start')}/{period.get('end')}"


def absolute(value: str) -> dict:
    return {
        "raw": value, "normalized": value, "period_type": "POINT_IN_TIME",
        "bbox": {"left": 100, "top": 100, "right": 180, "bottom": 120},
    }


def source_row(label: str) -> dict:
    return {
        "source_row_label": label,
        "source_row_bbox": {"left": 10, "top": 200, "right": 500, "bottom": 220},
    }


def base_e2() -> dict:
    return {
        "status": "FAIL",
        "failure_reason": "TEMPORAL_HYPOTHESIS_INCOMPLETE",
        "column_periods": [None, None],
        "canonical_period_keys": [],
        "alignment_evidence": [
            {"value_index": 0, "period": None, "child_header": {}, "parent_header": None},
            {"value_index": 1, "period": None, "child_header": {}, "parent_header": None},
        ],
    }


def test_atomic_failure_publishes_no_partial_periods() -> None:
    region = {"period_candidates": [relative("END_PERIOD"), relative("PREVIOUS_PERIOD")]}
    result = MODULE.enrich_relative_parent_evidence(
        base_e2(), region, Legacy(), DETAIL, "BALANCE_SHEET",
        "BÁO CÁO TÌNH HÌNH TÀI CHÍNH",
    )
    assert result["status"] == "FAIL"
    assert result["column_periods"] == []
    assert result["canonical_period_keys"] == []
    assert all(item["published_period"] is None for item in result["alignment_evidence"])
    assert result["temporal_resolution_audit"]["hypotheses"]


def test_atomic_success_publishes_all_periods() -> None:
    detail = {
        **DETAIL,
        "begin_period_candidates": MODULE.collect_comparative_evidence(
            {2: "So lieu so sanh tren bao cao tinh hinh tai chinh tai ngay 31/12/2025."},
            MODULE._source_dates,
        ),
    }
    region = {
        "bbox": {"left": 10, "top": 80, "right": 500, "bottom": 300},
        "period_candidates": [
            {**relative(semantic), "center_x": x,
             "bbox": {"left": x - 20, "right": x + 20, "top": 100, "bottom": 120}}
            for semantic, x in (("END_PERIOD", 300), ("BEGIN_PERIOD", 400))
        ],
    }
    result = MODULE.enrich_relative_parent_evidence(
        base_e2(), region, Legacy(), detail, "CASH_FLOW",
        "BÁO CÁO TÌNH HÌNH TÀI CHÍNH",
    )
    assert result["status"] == "PASS"
    assert len(result["column_periods"]) == 2
    assert all(item["published_period"] for item in result["alignment_evidence"])


def test_common_gate_delays_publication_until_final_decision() -> None:
    result = {
        "status": "PASS", "failure_reason": None,
        "column_periods": [{"type": "POINT_IN_TIME", "date": "2026-06-30"}],
        "canonical_period_keys": [["POINT_IN_TIME", "2026-06-30"]],
        "alignment_evidence": [{
            "value_index": 0,
            "period": {"type": "POINT_IN_TIME", "date": "2026-06-30"},
            "published_period": {"type": "POINT_IN_TIME", "date": "2026-06-30"},
        }],
        "temporal_resolution_audit": {"hypotheses": [{
            "value_index": 0, "resolved_semantic": "AS_OF",
            "resolution_status": "RESOLVED",
            "temporal_evidence_context": {"used_evidence_ids": ["child_0"]},
        }]},
    }
    gated = MODULE.apply_table_temporal_applicability_gate(result)
    assert gated["status"] == "PASS"
    assert gated["alignment_evidence"][0]["proposed_period"]
    assert gated["alignment_evidence"][0]["published_period"] is None
    finalized = MODULE.finalize_temporal_publication(
        gated, {"decision": "KEEP_VERIFIED", "reason": "SOURCE_PERIODS_AGREE_WITH_EXTRACTED"},
    )
    assert finalized["alignment_evidence"][0]["published_period"]
    assert finalized["temporal_resolution_audit"]["publication_lifecycle"]["stage"] == "PUBLISHED"


def test_common_gate_rejects_point_from_unverified_duration_endpoint() -> None:
    result = {
        "status": "PASS", "failure_reason": None,
        "column_periods": [{"type": "POINT_IN_TIME", "date": "2026-06-30"}],
        "canonical_period_keys": [["POINT_IN_TIME", "2026-06-30"]],
        "alignment_evidence": [{
            "value_index": 0,
            "period": {"type": "POINT_IN_TIME", "date": "2026-06-30"},
        }],
        "temporal_resolution_audit": {"hypotheses": [{
            "value_index": 0, "resolved_semantic": "DURATION",
            "resolution_status": "RESOLVED",
            "temporal_evidence_context": {"used_evidence_ids": ["parent_duration_0"]},
        }]},
    }
    gated = MODULE.apply_table_temporal_applicability_gate(result)
    assert gated["status"] == "FAIL"
    assert gated["failure_reason"] == "TEMPORAL_APPLICABILITY_UNVERIFIED"
    assert gated["column_periods"] == []
    assert gated["alignment_evidence"][0]["published_period"] is None


def test_column_centric_composition_splits_two_temporal_spans_on_one_ocr_line() -> None:
    texts = ["Ky", "6", "thang", "ket", "thuc", "ngay", "Tai", "ngay"]
    words = []
    left = 100
    for index, value in enumerate(texts):
        if index == 6:
            left = 500
        words.append({
            "text": value, "left": left, "top": 50,
            "right": left + 35, "bottom": 70, "token_id": f"w{index}",
        })
        left += 40
    spans = MODULE._temporal_spans_from_words(words)
    assert len(spans) == 2
    assert [span["semantic"] for span in spans] == ["DURATION", "AS_OF"]
    assert spans[0]["bbox"]["right"] < spans[1]["bbox"]["left"]
    assert all(span["token_ids"] for span in spans)


def test_c8_requires_expected_covered_and_assigned_membership_to_match() -> None:
    legacy = MODULE.load_legacy()
    parent = {
        "semantic": "DURATION", "quarter": None, "raw": "Ky 6 thang",
        "left": 100, "right": 400, "top": 20, "bottom": 40,
        "expected_child_ordinals": [0, 1],
        "covered_column_ordinals": [0, 1],
    }
    evidence = [{
        "value_index": 0,
        "source_column_ordinal": 0,
        "period": {"type": "RANGE", "start": "2026-01-01", "end": "2026-06-30"},
        "child_header": {"normalized": "2026-06-30", "bbox": {"left": 150, "right": 200}},
        "parent_header": parent,
    }]
    result = legacy.c8_parent_group_coverage({"alignment_evidence": evidence})
    assert result["passed"] is False
    assert result["details"] == "PARENT_EXPECTED_COVERED_ASSIGNED_MEMBERSHIP_MISMATCH"


def test_c8_allows_independent_unparented_child_with_direct_source_header() -> None:
    legacy = MODULE.load_legacy()
    parent = {
        "semantic": "DURATION", "quarter": None, "raw": "Ky 6 thang",
        "left": 100, "right": 250, "top": 20, "bottom": 40,
        "expected_child_ordinals": [0], "covered_column_ordinals": [0],
    }
    evidence = [
        {
            "value_index": 0, "period": {"type": "RANGE", "start": "2026-01-01", "end": "2026-06-30"},
            "child_header": {"normalized": "2026-06-30", "bbox": {"left": 150, "right": 200}},
            "parent_header": parent,
        },
        {
            "value_index": 1, "period": {"type": "POINT_IN_TIME", "date": "2025-12-31"},
            "child_header": {"normalized": "2025-12-31", "bbox": {"left": 350, "right": 400}},
            "parent_header": None,
        },
    ]
    result = legacy.c8_parent_group_coverage({"alignment_evidence": evidence})
    assert result["passed"] is True


def test_c8_blocks_parent_derived_period_when_expected_membership_is_unverified() -> None:
    legacy = MODULE.load_legacy()
    parent = {
        "semantic": "DURATION", "quarter": None, "raw": "Ky 6 thang",
        "left": 100, "right": 400, "top": 20, "bottom": 40,
        "expected_child_ordinals": None,
        "expected_membership_verification_status": "UNVERIFIED",
        "covered_column_ordinals": [0, 1],
    }
    evidence = [
        {
            "value_index": index,
            "source_column_ordinal": index,
            "period": {"type": "RANGE", "start": "2026-01-01", "end": "2026-06-30"},
            "child_header": {"normalized": "2026-06-30", "bbox": {"left": 150 + 100 * index, "right": 200 + 100 * index}},
            "parent_header": parent,
            "parent_membership_required": True,
        }
        for index in (0, 1)
    ]
    result = legacy.c8_parent_group_coverage({"alignment_evidence": evidence})
    assert result["passed"] is False
    assert result["status"] == "C8_UNVERIFIED"
    assert result["details"] == "EXPECTED_PARENT_MEMBERSHIP_UNVERIFIED"


def test_c8_is_not_applicable_to_direct_child_periods() -> None:
    legacy = MODULE.load_legacy()
    parent = {
        "semantic": "AS_OF", "quarter": None, "raw": "Tai ngay",
        "left": 100, "right": 400, "top": 20, "bottom": 40,
        "expected_child_ordinals": None,
        "expected_membership_verification_status": "UNVERIFIED",
        "covered_column_ordinals": [0, 1],
    }
    evidence = [
        {
            "value_index": index,
            "source_column_ordinal": index,
            "period": {"type": "POINT_IN_TIME", "date": f"202{6-index}-06-30"},
            "child_header": {"normalized": f"202{6-index}-06-30", "bbox": {"left": 150 + 100 * index, "right": 200 + 100 * index}},
            "parent_header": parent,
            "parent_membership_required": False,
        }
        for index in (0, 1)
    ]
    result = legacy.c8_parent_group_coverage({"alignment_evidence": evidence})
    assert result["passed"] is True
    assert result["status"] == "C8_NOT_APPLICABLE"


def test_A_date_with_explicit_snapshot_row_publishes_point() -> None:
    region = {"period_candidates": [absolute("2026-06-30"), absolute("2025-12-31")], "candidate_lines": []}
    result = MODULE.enrich_relative_parent_evidence(
        base_e2(), region, Legacy(), DETAIL, None, "",
        change_level="A", source_row=source_row("Số dư cuối kỳ"),
    )
    assert result["status"] == "PASS"
    assert all(period["type"] == "POINT_IN_TIME" for period in result["column_periods"])
    assert [
        item["source_column_ordinal"] for item in result["alignment_evidence"]
    ] == [0, 1]
    assert all(item.get("header_path_id") for item in result["alignment_evidence"])


def test_A_date_with_duration_row_does_not_publish_point() -> None:
    region = {"period_candidates": [absolute("2026-06-30"), absolute("2025-06-30")], "candidate_lines": []}
    result = MODULE.enrich_relative_parent_evidence(
        base_e2(), region, Legacy(), DETAIL, None, "",
        change_level="A", source_row=source_row("Phát sinh trong kỳ"),
    )
    assert result["status"] == "FAIL"
    assert result["column_periods"] == []


def test_A_generic_row_does_not_decide_point_or_range() -> None:
    region = {"period_candidates": [absolute("2026-06-30"), absolute("2025-06-30")], "candidate_lines": []}
    result = MODULE.enrich_relative_parent_evidence(
        base_e2(), region, Legacy(), DETAIL, None, "",
        change_level="A", source_row=source_row("Doanh thu"),
    )
    assert result["status"] == "FAIL"
    assert result["failure_reason"] == "TEMPORAL_SEMANTICS_UNRESOLVED"


def test_B_binds_explicit_start_end_by_column_order() -> None:
    region = {
        "period_candidates": [absolute("2025-06-30"), absolute("2024-06-30")],
        "candidate_lines": ["Từ ngày 01/01/2025 Từ ngày 01/01/2024"],
    }
    result = MODULE.enrich_relative_parent_evidence(
        base_e2(), region, Legacy(), DETAIL, None, "",
        change_level="AB", source_row=source_row("Mua hàng hóa dịch vụ"),
    )
    assert result["status"] == "PASS"
    assert [(p["start"], p["end"]) for p in result["column_periods"]] == [
        ("2025-01-01", "2025-06-30"), ("2024-01-01", "2024-06-30"),
    ]


def test_C_scoped_duration_converts_endpoint_to_range() -> None:
    region = {
        "period_candidates": [absolute("2025-09-30"), absolute("2024-09-30")],
        "candidate_lines": ["Kỳ 9 tháng kết thúc ngày", "30/09/2025 30/09/2024"],
    }
    result = MODULE.enrich_relative_parent_evidence(
        base_e2(), region, Legacy(), DETAIL, None, "",
        change_level="ABC", source_row=source_row("Doanh thu"),
    )
    assert result["status"] == "PASS"
    assert result["column_periods"][0]["start"] == "2025-01-01"


def test_semantic_v1_does_not_trust_date_parser_point_label() -> None:
    region = {
        "period_candidates": [absolute("2026-06-30"), absolute("2025-06-30")],
        "candidate_lines": [],
    }
    seeded = base_e2()
    for item, date_value in zip(seeded["alignment_evidence"], ("2026-06-30", "2025-06-30")):
        item["period"] = {"type": "POINT_IN_TIME", "date": date_value, "label": date_value}
    result = MODULE.enrich_relative_parent_evidence(
        seeded, region, Legacy(), DETAIL, None, "",
        change_level="SEMANTIC_V1", source_row=source_row("Doanh thu"), page_number=7,
    )
    assert result["status"] == "FAIL"
    assert result["failure_reason"] == "TEMPORAL_SEMANTICS_UNRESOLVED"
    assert result["column_periods"] == []
    assert all(item["published_period"] is None for item in result["alignment_evidence"])


def test_semantic_v1_snapshot_row_publishes_verified_point() -> None:
    region = {
        "period_candidates": [absolute("2026-06-30"), absolute("2025-12-31")],
        "candidate_lines": [],
    }
    result = MODULE.enrich_relative_parent_evidence(
        base_e2(), region, Legacy(), DETAIL, None, "",
        change_level="SEMANTIC_V1", source_row=source_row("So du cuoi ky"), page_number=8,
    )
    assert result["status"] == "PASS"
    assert all(period["type"] == "POINT_IN_TIME" for period in result["column_periods"])
    contexts = result["temporal_resolution_audit"]["value_temporal_evidence_contexts"]
    assert len(contexts) == 2
    assert all(context["used_evidence_ids"] for context in contexts)


def test_semantic_v1_duration_row_constructs_range_not_point() -> None:
    region = {
        "period_candidates": [absolute("2025-09-30"), absolute("2024-09-30")],
        "candidate_lines": ["Ky 9 thang ket thuc ngay", "30/09/2025 30/09/2024"],
    }
    result = MODULE.enrich_relative_parent_evidence(
        base_e2(), region, Legacy(), DETAIL, None, "",
        change_level="SEMANTIC_V1", source_row=source_row("Phat sinh trong ky"), page_number=9,
    )
    assert result["status"] == "PASS"
    assert [(period["type"], period["start"], period["end"]) for period in result["column_periods"]] == [
        ("RANGE", "2025-01-01", "2025-09-30"),
        ("RANGE", "2024-01-01", "2024-09-30"),
    ]


def page_line(text: str, top: int, bottom: int, left: int = 0, right: int = 900):
    return SimpleNamespace(text=text, top=top, bottom=bottom, left=left, right=right)


def quarter(value: str) -> dict:
    return {
        "raw": f"Quy {value[-1]} nam {value[:4]}",
        "normalized": value,
        "period_type": "QUARTER",
        "bbox": {"left": 100, "top": 100, "right": 180, "bottom": 120},
    }


def test_semantic_v2_materializes_local_snapshot_cue_per_value() -> None:
    region = {
        "bbox": {"left": 0, "top": 100, "right": 900, "bottom": 500},
        "period_candidates": [absolute("2026-06-30"), absolute("2025-12-31")],
        "candidate_lines": ["Tai ngay 30/06/2026", "30/06/2026 31/12/2025"],
    }
    result = MODULE.enrich_relative_parent_evidence(
        base_e2(), region, Legacy(), DETAIL, None, "",
        change_level="SEMANTIC_V2",
        page_lines=[
            page_line("Bao cao tai chinh Quy 2 nam 2026", 40, 80),
            page_line("Tai ngay 30/06/2026", 105, 125),
        ],
        source_row=source_row("Phai thu khach hang"), page_number=10,
    )
    assert result["status"] == "PASS"
    assert all(period["type"] == "POINT_IN_TIME" for period in result["column_periods"])
    contexts = result["temporal_resolution_audit"]["value_temporal_evidence_contexts"]
    assert all(
        any(item["kind"] == "LOCAL_TABLE_CONTEXT" for item in context["evidence_items"])
        for context in contexts
    )


def test_semantic_v2_explicit_quarter_header_is_column_scoped_range() -> None:
    region = {
        "bbox": {"left": 0, "top": 90, "right": 900, "bottom": 500},
        "period_candidates": [quarter("2026-Q2"), quarter("2025-Q2")],
        "candidate_lines": ["Quy 2 nam 2026 Quy 2 nam 2025"],
    }
    result = MODULE.enrich_relative_parent_evidence(
        base_e2(), region, Legacy(), DETAIL, None, "",
        change_level="SEMANTIC_V2", source_row=source_row("Doanh thu"), page_number=11,
    )
    assert result["status"] == "PASS"
    assert [(period["start"], period["end"]) for period in result["column_periods"]] == [
        ("2026-04-01", "2026-06-30"),
        ("2025-04-01", "2025-06-30"),
    ]


def test_semantic_v2_does_not_use_domain_row_name_as_snapshot_evidence() -> None:
    region = {
        "bbox": {"left": 0, "top": 100, "right": 900, "bottom": 500},
        "period_candidates": [absolute("2026-06-30"), absolute("2025-12-31")],
        "candidate_lines": ["30/06/2026 31/12/2025"],
    }
    result = MODULE.enrich_relative_parent_evidence(
        base_e2(), region, Legacy(), DETAIL, None, "",
        change_level="SEMANTIC_V2",
        source_row=source_row("Phai thu khach hang"), page_number=12,
    )
    assert result["status"] == "FAIL"
    assert result["failure_reason"] == "TEMPORAL_SEMANTICS_UNRESOLVED"


def test_controlled_ocr_normalization_preserves_temporal_meaning() -> None:
    normalized = MODULE._normalize_temporal_ocr_text("Tir ngdy 01/01/2025 d6n ngny 30/06/2025")
    assert normalized == "tu ngay 01/01/2025 den ngay 30/06/2025"


def test_semantic_v2_does_not_broadcast_duration_across_mixed_column_endpoints() -> None:
    region = {
        "bbox": {"left": 0, "top": 100, "right": 900, "bottom": 500},
        "period_candidates": [absolute("2026-06-30"), absolute("2025-12-31")],
        "candidate_lines": [
            "Ky 6 thang ket thuc ngay Nam tai chinh ket thuc ngay",
            "30/06/2026 31/12/2025",
        ],
    }
    result = MODULE.enrich_relative_parent_evidence(
        base_e2(), region, Legacy(), DETAIL, None, "",
        change_level="SEMANTIC_V2",
        page_lines=[
            page_line("Ky 6 thang ket thuc ngay Nam tai chinh ket thuc ngay", 105, 125),
            page_line("30/06/2026 31/12/2025", 130, 150),
        ],
        source_row=source_row("Doanh thu"), page_number=13,
    )
    assert result["status"] == "FAIL"
    assert result["failure_reason"] == "DURATION_CUE_SCOPE_UNVERIFIED"


def test_repeated_child_groups_produce_independent_verified_membership() -> None:
    parents = [
        {"raw": "Quy II", "left": 140, "top": 20, "right": 220, "bottom": 40},
        {"raw": "Luy ke", "left": 540, "top": 20, "right": 640, "bottom": 40},
    ]
    evidence = []
    periods = []
    for index, (year, center) in enumerate(zip(
        ["2025", "2024", "2025", "2024"], [100, 260, 500, 680], strict=True,
    )):
        periods.append({
            "period_type": "YEAR", "normalized": year,
            "bbox": {"left": center - 20, "top": 60, "right": center + 20, "bottom": 80},
        })
        evidence.append({"value_index": index, "parent_header": dict(parents[index // 2])})
    MODULE._attach_repeated_child_group_membership_contract(evidence, periods)
    assert evidence[0]["parent_header"]["expected_child_ordinals"] == [0, 1]
    assert evidence[2]["parent_header"]["expected_child_ordinals"] == [2, 3]
    assert all(
        item["parent_header"]["expected_membership_verification_status"] == "VERIFIED"
        for item in evidence
    )


def test_single_parent_cannot_self_verify_membership() -> None:
    parent = {"raw": "Quy II", "left": 140, "top": 20, "right": 220, "bottom": 40}
    periods = [
        {"period_type": "YEAR", "normalized": year,
         "bbox": {"left": center - 20, "top": 60, "right": center + 20, "bottom": 80}}
        for year, center in [("2025", 100), ("2024", 260)]
    ]
    evidence = [
        {"value_index": index, "parent_header": dict(parent)} for index in range(2)
    ]
    MODULE._attach_repeated_child_group_membership_contract(evidence, periods)
    assert all(
        item["parent_header"].get("expected_membership_verification_status") is None
        for item in evidence
    )

