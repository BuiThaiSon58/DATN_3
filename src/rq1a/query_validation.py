"""Structural and semantic validation for the frozen RQ1a query set."""

from __future__ import annotations

import re
import unicodedata
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path
from typing import Any

from src.rq1a.common import (
    EXPECTED_QUERY_IDS,
    EXPECTED_QUERY_ID_SET,
    JsonObject,
    Issue,
    atomic_write_json,
    atomic_write_jsonl,
    duplicate_values,
    issue,
    read_json_records,
    sha256_file,
)


TOP_LEVEL_FIELDS = frozenset(
    {
        "query_id",
        "query",
        "gold_query_provenance",
        "required_fields",
        "gold_evidence",
        "annotation_status",
        "annotation_note",
        "annotator",
    }
)
PROVENANCE_FIELDS = frozenset(
    {"company", "reporting_period", "evidence_periods", "scope", "statement_type"}
)
NEW_REQUIRED_FIELDS = (
    "company",
    "reporting_period",
    "evidence_periods",
    "scope",
    "statement_type",
)
ALLOWED_COMPANIES = frozenset({"FPT", "HPG", "VNM"})
ALLOWED_SCOPES = frozenset({"CONSOLIDATED", "SEPARATE"})
ALLOWED_STATEMENT_TYPES = frozenset(
    {
        "BALANCE_SHEET",
        "INCOME_STATEMENT",
        "CASH_FLOW",
        "NOTES",
        "REVIEW_REPORT",
        "MANAGEMENT_REPORT",
        "TABLE_OF_CONTENTS",
        "CORPORATE_INFORMATION",
    }
)
QUARTER_SUFFIXES = {
    1: ("01-01", "03-31"),
    2: ("04-01", "06-30"),
    3: ("07-01", "09-30"),
    4: ("10-01", "12-31"),
}


def _query_number(query_id: str) -> int:
    return int(query_id[1:])


def _quarter_bounds(year: int, quarter: int) -> tuple[str, str]:
    start_suffix, end_suffix = QUARTER_SUFFIXES[quarter]
    return f"{year:04d}-{start_suffix}", f"{year:04d}-{end_suffix}"


def _parse_date(value: Any, query_id: str, field: str, errors: list[Issue]) -> date | None:
    if not isinstance(value, str):
        errors.append(issue("Expected YYYY-MM-DD string.", query_id=query_id, field=field))
        return None
    try:
        return date.fromisoformat(value)
    except ValueError:
        errors.append(issue("Invalid YYYY-MM-DD date.", query_id=query_id, field=field, value=value))
        return None


def _validate_reporting_period(value: Any, query_id: str, errors: list[Issue]) -> None:
    field = "gold_query_provenance.reporting_period"
    required = {"type", "label", "start", "end"}
    if not isinstance(value, dict):
        errors.append(issue("Reporting period must be an object.", query_id=query_id, field=field))
        return
    if set(value) != required:
        errors.append(
            issue(
                "Reporting period must contain exactly type, label, start, end.",
                query_id=query_id,
                field=field,
                actual_fields=sorted(value),
            )
        )
    if value.get("type") != "QUARTER":
        errors.append(issue("Reporting period type must be QUARTER.", query_id=query_id, field=f"{field}.type"))
    label = value.get("label")
    match = re.fullmatch(r"(\d{4})-Q([1-4])", label) if isinstance(label, str) else None
    if match is None:
        errors.append(issue("Reporting period label must be YYYY-Q1..Q4.", query_id=query_id, field=f"{field}.label"))
    start = _parse_date(value.get("start"), query_id, f"{field}.start", errors)
    end = _parse_date(value.get("end"), query_id, f"{field}.end", errors)
    if start is not None and end is not None and start > end:
        errors.append(issue("Reporting period start is after end.", query_id=query_id, field=field))
    if match:
        expected_start, expected_end = _quarter_bounds(int(match.group(1)), int(match.group(2)))
        if value.get("start") != expected_start or value.get("end") != expected_end:
            errors.append(
                issue(
                    "Reporting period label/start/end are inconsistent.",
                    query_id=query_id,
                    field=field,
                    expected_start=expected_start,
                    expected_end=expected_end,
                )
            )


def _validate_range_label(period: JsonObject, query_id: str, field: str, errors: list[Issue]) -> None:
    label = period.get("label")
    if not isinstance(label, str) or not label:
        errors.append(issue("RANGE label must be non-empty.", query_id=query_id, field=f"{field}.label"))
        return
    quarter = re.fullmatch(r"(\d{4})-Q([1-4])", label)
    if quarter:
        expected = _quarter_bounds(int(quarter.group(1)), int(quarter.group(2)))
        if (period.get("start"), period.get("end")) != expected:
            errors.append(
                issue(
                    "Quarter RANGE label/start/end are inconsistent.",
                    query_id=query_id,
                    field=field,
                    expected_start=expected[0],
                    expected_end=expected[1],
                )
            )
        return
    half = re.fullmatch(r"(\d{4})-H1", label)
    if half:
        expected = (f"{half.group(1)}-01-01", f"{half.group(1)}-06-30")
        if (period.get("start"), period.get("end")) != expected:
            errors.append(
                issue(
                    "H1 RANGE label/start/end are inconsistent.",
                    query_id=query_id,
                    field=field,
                    expected_start=expected[0],
                    expected_end=expected[1],
                )
            )


def _validate_evidence_periods(value: Any, query_id: str, errors: list[Issue]) -> None:
    field = "gold_query_provenance.evidence_periods"
    if not isinstance(value, list):
        errors.append(issue("Evidence periods must be a list.", query_id=query_id, field=field))
        return
    seen: set[str] = set()
    for index, period in enumerate(value):
        item_field = f"{field}[{index}]"
        if not isinstance(period, dict):
            errors.append(issue("Evidence period must be an object.", query_id=query_id, field=item_field))
            continue
        period_type = period.get("type")
        if period_type == "POINT_IN_TIME":
            if set(period) != {"type", "label", "date"}:
                errors.append(
                    issue(
                        "POINT_IN_TIME must contain exactly type, label, date.",
                        query_id=query_id,
                        field=item_field,
                        actual_fields=sorted(period),
                    )
                )
            _parse_date(period.get("date"), query_id, f"{item_field}.date", errors)
            if period.get("label") != period.get("date"):
                errors.append(issue("POINT_IN_TIME label must equal date.", query_id=query_id, field=item_field))
        elif period_type == "RANGE":
            if set(period) != {"type", "label", "start", "end"}:
                errors.append(
                    issue(
                        "RANGE must contain exactly type, label, start, end.",
                        query_id=query_id,
                        field=item_field,
                        actual_fields=sorted(period),
                    )
                )
            start = _parse_date(period.get("start"), query_id, f"{item_field}.start", errors)
            end = _parse_date(period.get("end"), query_id, f"{item_field}.end", errors)
            if start is not None and end is not None and start > end:
                errors.append(issue("RANGE start is after end.", query_id=query_id, field=item_field))
            _validate_range_label(period, query_id, item_field, errors)
        else:
            errors.append(
                issue(
                    "Evidence period type must be POINT_IN_TIME or RANGE.",
                    query_id=query_id,
                    field=f"{item_field}.type",
                )
            )
        signature = repr(sorted(period.items()))
        if signature in seen:
            errors.append(issue("Duplicate evidence period.", query_id=query_id, field=item_field))
        seen.add(signature)


def _validate_required_fields(row: JsonObject, errors: list[Issue]) -> None:
    query_id = str(row.get("query_id"))
    value = row.get("required_fields")
    if not isinstance(value, list) or not all(isinstance(item, str) for item in value):
        errors.append(issue("required_fields must be a list of strings.", query_id=query_id, field="required_fields"))
        return
    duplicates = duplicate_values(value)
    if duplicates:
        errors.append(issue("Duplicate required fields.", query_id=query_id, field="required_fields", values=duplicates))
    unknown = sorted(set(value) - PROVENANCE_FIELDS)
    if unknown:
        errors.append(issue("Unknown required fields.", query_id=query_id, field="required_fields", values=unknown))
    if query_id in EXPECTED_QUERY_IDS[22:] and value != list(NEW_REQUIRED_FIELDS):
        errors.append(
            issue(
                "Q025-Q089 must contain all five required fields in canonical order.",
                query_id=query_id,
                field="required_fields",
                expected=list(NEW_REQUIRED_FIELDS),
                actual=value,
            )
        )
    provenance = row.get("gold_query_provenance")
    if isinstance(provenance, dict):
        for name in value:
            if name not in PROVENANCE_FIELDS:
                continue
            field_value = provenance.get(name)
            if field_value is None or field_value == "":
                errors.append(
                    issue(
                        "Required provenance value is null or empty.",
                        query_id=query_id,
                        field=f"gold_query_provenance.{name}",
                    )
                )
            if name == "evidence_periods" and field_value == []:
                errors.append(
                    issue(
                        "Required evidence_periods is empty.",
                        query_id=query_id,
                        field="gold_query_provenance.evidence_periods",
                    )
                )


def _normalize_text(text: str) -> str:
    return " ".join(unicodedata.normalize("NFC", text).casefold().split())


def _date_token_to_iso(groups: tuple[str, str, str]) -> str | None:
    try:
        return date(int(groups[2]), int(groups[1]), int(groups[0])).isoformat()
    except ValueError:
        return None


def _evidence_sets(provenance: JsonObject) -> tuple[set[str], set[tuple[str, str]]]:
    points: set[str] = set()
    ranges: set[tuple[str, str]] = set()
    periods = provenance.get("evidence_periods")
    if not isinstance(periods, list):
        return points, ranges
    for period in periods:
        if not isinstance(period, dict):
            continue
        if period.get("type") == "POINT_IN_TIME" and isinstance(period.get("date"), str):
            points.add(period["date"])
        elif period.get("type") == "RANGE":
            start, end = period.get("start"), period.get("end")
            if isinstance(start, str) and isinstance(end, str):
                ranges.add((start, end))
    return points, ranges


def _validate_semantics(row: JsonObject, errors: list[Issue], warnings: list[Issue]) -> None:
    query_id = row.get("query_id")
    query = row.get("query")
    provenance = row.get("gold_query_provenance")
    if not isinstance(query_id, str) or not isinstance(query, str) or not isinstance(provenance, dict):
        return
    text = _normalize_text(query)

    companies = {
        company for company in ALLOWED_COMPANIES
        if re.search(rf"(?<!\w){company.casefold()}(?!\w)", text)
    }
    if companies and provenance.get("company") not in companies:
        errors.append(
            issue(
                "Company in query text conflicts with gold provenance.",
                query_id=query_id,
                field="gold_query_provenance.company",
                text_companies=sorted(companies),
                annotated=provenance.get("company"),
            )
        )

    consolidated = "hợp nhất" in text
    separate = "công ty mẹ" in text or bool(re.search(r"(?<!\w)riêng(?!\w)", text))
    if consolidated and separate:
        errors.append(issue("Query contains both consolidated and separate wording.", query_id=query_id, field="query"))
    elif consolidated and provenance.get("scope") != "CONSOLIDATED":
        errors.append(issue("'hợp nhất' conflicts with scope.", query_id=query_id, field="gold_query_provenance.scope"))
    elif separate and provenance.get("scope") != "SEPARATE":
        errors.append(issue("'riêng/công ty mẹ' conflicts with scope.", query_id=query_id, field="gold_query_provenance.scope"))

    statement_types: set[str] = set()
    if "báo cáo soát xét" in text:
        statement_types = {"REVIEW_REPORT"}
    elif any(
        value in text
        for value in (
            "báo cáo của ban điều hành",
            "báo cáo của ban giám đốc",
            "báo cáo của ban tổng giám đốc",
        )
    ):
        statement_types = {"MANAGEMENT_REPORT"}
    elif "mục lục" in text:
        statement_types = {"TABLE_OF_CONTENTS"}
    elif any(value in text for value in ("thông tin về công ty", "thông tin doanh nghiệp")):
        statement_types = {"CORPORATE_INFORMATION"}
    else:
        if "báo cáo tình hình tài chính" in text or "bảng cân đối kế toán" in text:
            statement_types.add("BALANCE_SHEET")
        if "báo cáo kết quả hoạt động kinh doanh" in text or "báo cáo kết quả kinh doanh" in text:
            statement_types.add("INCOME_STATEMENT")
        if "báo cáo lưu chuyển tiền tệ" in text:
            statement_types.add("CASH_FLOW")
        if "thuyết minh" in text:
            statement_types.add("NOTES")
    if len(statement_types) > 1:
        warnings.append(
            issue("Multiple explicit statement types detected; review manually.", query_id=query_id, values=sorted(statement_types))
        )
    if statement_types and provenance.get("statement_type") not in statement_types:
        errors.append(
            issue(
                "Statement wording conflicts with gold provenance.",
                query_id=query_id,
                field="gold_query_provenance.statement_type",
                text_types=sorted(statement_types),
                annotated=provenance.get("statement_type"),
            )
        )

    reporting = provenance.get("reporting_period")
    reporting_label = reporting.get("label") if isinstance(reporting, dict) else None
    source_matches = re.findall(
        r"(?:bctc|báo cáo|bảng cân đối kế toán)[^.!?]{0,140}?(?<!\w)q([1-4])\s*/\s*(\d{4})(?!\d)",
        text,
    )
    all_matches = re.findall(r"(?<!\w)q([1-4])\s*/\s*(\d{4})(?!\d)", text)
    primary = source_matches[0] if source_matches else (all_matches[0] if all_matches else None)
    if primary is not None:
        expected_label = f"{primary[1]}-Q{primary[0]}"
        if reporting_label != expected_label:
            errors.append(
                issue(
                    "Reporting period in query text conflicts with gold provenance.",
                    query_id=query_id,
                    field="gold_query_provenance.reporting_period.label",
                    text_period=expected_label,
                    annotated=reporting_label,
                )
            )

    points, ranges = _evidence_sets(provenance)
    date_tokens = {
        converted
        for match in re.finditer(r"(?<!\d)(\d{1,2})/(\d{1,2})/(\d{4})(?!\d)", text)
        if (converted := _date_token_to_iso(match.groups())) is not None
    }
    for value in sorted(date_tokens - points):
        warnings.append(
            issue(
                "Date appears in query without a matching POINT_IN_TIME; it may be a range boundary.",
                query_id=query_id,
                field="gold_query_provenance.evidence_periods",
                date=value,
            )
        )

    requested_ranges: set[tuple[str, str]] = set()
    range_patterns = (
        r"(?:trong|kỳ so sánh|áp dụng cho kỳ)\s+q([1-4])\s*/\s*(\d{4})",
        r"so với[^.!?]{0,40}?q([1-4])\s*/\s*(\d{4})",
    )
    for pattern in range_patterns:
        for quarter, year in re.findall(pattern, text):
            requested_ranges.add(_quarter_bounds(int(year), int(quarter)))
    for year in re.findall(r"sáu tháng đầu năm\s+(\d{4})", text):
        requested_ranges.add((f"{year}-01-01", f"{year}-06-30"))
    for match in re.finditer(r"kỳ ba tháng kết thúc ngày\s+(\d{1,2})/(\d{1,2})/(\d{4})", text):
        end = _date_token_to_iso(match.groups())
        if end is not None:
            requested_ranges.add((f"{match.group(3)}-01-01", end))
    for match in re.finditer(r"kỳ sáu tháng kết thúc ngày\s+(\d{1,2})/(\d{1,2})/(\d{4})", text):
        end = _date_token_to_iso(match.groups())
        if end is not None:
            requested_ranges.add((f"{match.group(3)}-01-01", end))
    for value in sorted(requested_ranges - ranges):
        errors.append(
            issue(
                "Evidence RANGE clearly requested by query is absent.",
                query_id=query_id,
                field="gold_query_provenance.evidence_periods",
                expected_start=value[0],
                expected_end=value[1],
            )
        )


def validate_queries(rows: list[JsonObject], parse_errors: list[Issue]) -> JsonObject:
    """Validate the complete 87-query RQ1a set without mutating records."""
    schema_errors: list[Issue] = []
    provenance_errors: list[Issue] = []
    required_field_errors: list[Issue] = []
    mismatches: list[Issue] = []
    warnings: list[Issue] = []

    ids = [row.get("query_id") for row in rows]
    string_ids = [value for value in ids if isinstance(value, str)]
    duplicate_ids = duplicate_values(string_ids)
    missing_ids = sorted(EXPECTED_QUERY_ID_SET - set(string_ids), key=_query_number)
    unexpected_ids = sorted(set(string_ids) - EXPECTED_QUERY_ID_SET)
    if ids != list(EXPECTED_QUERY_IDS):
        schema_errors.append(issue("Queries must be in canonical numeric order with Q023/Q024 absent."))

    texts: dict[str, list[str]] = defaultdict(list)
    for row in rows:
        query_id_value = row.get("query_id")
        query_id = query_id_value if isinstance(query_id_value, str) else repr(query_id_value)
        if not isinstance(query_id_value, str) or re.fullmatch(r"Q\d{3}", query_id_value) is None:
            schema_errors.append(issue("query_id must match Qxxx.", query_id=query_id, field="query_id"))
        if set(row) != TOP_LEVEL_FIELDS:
            schema_errors.append(
                issue(
                    "Top-level schema must contain exactly eight canonical fields.",
                    query_id=query_id,
                    missing=sorted(TOP_LEVEL_FIELDS - set(row)),
                    extra=sorted(set(row) - TOP_LEVEL_FIELDS),
                )
            )
        query = row.get("query")
        if not isinstance(query, str) or not query.strip():
            schema_errors.append(issue("query must be a non-empty string.", query_id=query_id, field="query"))
        else:
            texts[query].append(query_id)
        if row.get("annotation_status") != "ANNOTATED":
            schema_errors.append(issue("annotation_status must be ANNOTATED.", query_id=query_id, field="annotation_status"))
        annotator = row.get("annotator")
        if annotator is None or (isinstance(annotator, str) and not annotator.strip()):
            schema_errors.append(issue("annotator must not be null or empty.", query_id=query_id, field="annotator"))
        if not isinstance(row.get("annotation_note"), str):
            schema_errors.append(issue("annotation_note must be a string.", query_id=query_id, field="annotation_note"))
        if not isinstance(row.get("gold_evidence"), list):
            schema_errors.append(issue("gold_evidence must be a list.", query_id=query_id, field="gold_evidence"))

        provenance = row.get("gold_query_provenance")
        if not isinstance(provenance, dict):
            provenance_errors.append(issue("gold_query_provenance must be an object.", query_id=query_id))
        else:
            if set(provenance) != PROVENANCE_FIELDS:
                provenance_errors.append(
                    issue(
                        "Gold provenance must contain exactly five canonical fields.",
                        query_id=query_id,
                        missing=sorted(PROVENANCE_FIELDS - set(provenance)),
                        extra=sorted(set(provenance) - PROVENANCE_FIELDS),
                    )
                )
            if provenance.get("company") not in ALLOWED_COMPANIES:
                provenance_errors.append(issue("Invalid company.", query_id=query_id, value=provenance.get("company")))
            if provenance.get("scope") not in ALLOWED_SCOPES:
                provenance_errors.append(issue("Invalid scope.", query_id=query_id, value=provenance.get("scope")))
            if provenance.get("statement_type") not in ALLOWED_STATEMENT_TYPES:
                provenance_errors.append(
                    issue("Invalid statement_type.", query_id=query_id, value=provenance.get("statement_type"))
                )
            _validate_reporting_period(provenance.get("reporting_period"), query_id, provenance_errors)
            _validate_evidence_periods(provenance.get("evidence_periods"), query_id, provenance_errors)

        _validate_required_fields(row, required_field_errors)
        _validate_semantics(row, mismatches, warnings)

    duplicate_texts = [
        {"query_ids": query_ids, "query": text}
        for text, query_ids in texts.items()
        if len(query_ids) > 1
    ]
    for duplicate in duplicate_texts:
        schema_errors.append(issue("Exact duplicate query text.", **duplicate))

    status = "PASS" if not any(
        (parse_errors, duplicate_ids, missing_ids, unexpected_ids, schema_errors,
         provenance_errors, required_field_errors, mismatches)
    ) else "FAIL"
    counts = {
        "company": dict(sorted(Counter((row.get("gold_query_provenance") or {}).get("company") for row in rows).items(), key=lambda item: str(item[0]))),
        "scope": dict(sorted(Counter((row.get("gold_query_provenance") or {}).get("scope") for row in rows).items(), key=lambda item: str(item[0]))),
        "statement_type": dict(sorted(Counter((row.get("gold_query_provenance") or {}).get("statement_type") for row in rows).items(), key=lambda item: str(item[0]))),
        "reporting_period": dict(sorted(Counter(((row.get("gold_query_provenance") or {}).get("reporting_period") or {}).get("label") for row in rows).items(), key=lambda item: str(item[0]))),
    }
    return {
        "status": status,
        "query_count": len(rows),
        "expected_query_count": len(EXPECTED_QUERY_IDS),
        "duplicate_ids": duplicate_ids,
        "missing_ids": missing_ids,
        "unexpected_ids": unexpected_ids,
        "q023_q024_absent": all(value not in string_ids for value in ("Q023", "Q024")),
        "parse_errors": parse_errors,
        "schema_errors": schema_errors,
        "provenance_errors": provenance_errors,
        "required_field_errors": required_field_errors,
        "query_provenance_mismatches": mismatches,
        "duplicate_query_texts": duplicate_texts,
        "warnings": warnings,
        "counts": counts,
        "validation_policy": {
            "provenance_auto_repair": False,
            "gold_evidence_used_for_relevance": False,
            "retrieval_results_read": False,
        },
    }


def validate_and_freeze_queries(input_path: Path, output_path: Path, report_path: Path) -> JsonObject:
    """Validate queries and atomically freeze them only when validation passes."""
    rows, parse_errors = read_json_records(input_path)
    report = validate_queries(rows, parse_errors)
    report["input_file"] = str(input_path)
    report["input_sha256"] = sha256_file(input_path) if input_path.exists() else None
    report["frozen_query_file"] = str(output_path)
    report["frozen_query_written"] = False
    if report["status"] == "PASS":
        atomic_write_jsonl(output_path, rows)
        report["frozen_query_written"] = True
        report["frozen_query_sha256"] = sha256_file(output_path)
    atomic_write_json(report_path, report)
    return report
