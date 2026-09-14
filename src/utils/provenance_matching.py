"""Shared provenance normalization and matching for Hard and Soft stages."""

from __future__ import annotations

import calendar
import re
from datetime import date
from pathlib import Path
from typing import Any, Iterable, Mapping

from src.utils.io import read_jsonl


PROVENANCE_FIELDS = (
    "company",
    "reporting_period",
    "evidence_periods",
    "scope",
    "statement_type",
)
PROVENANCE_MODES = {"gold", "extracted"}
STATEMENT_TYPES = frozenset({
    "BALANCE_SHEET",
    "INCOME_STATEMENT",
    "CASH_FLOW",
    "NOTES",
    "REVIEW_REPORT",
    "MANAGEMENT_REPORT",
    "TABLE_OF_CONTENTS",
    "CORPORATE_INFORMATION",
})


class GoldProvenanceUnavailableError(RuntimeError):
    """Raised when a frozen candidate lacks completed human provenance."""


def _normalized_token(value: Any) -> str | None:
    if value is None:
        return None
    normalized = re.sub(r"[\s-]+", "_", str(value).strip()).upper()
    return normalized or None


def _normalize_company(value: Any) -> str | None:
    normalized = _normalized_token(value)
    return normalized.replace("_", "") if normalized else None


def _normalize_scope(value: Any) -> str | None:
    normalized = _normalized_token(value)
    aliases = {
        "HOP_NHAT": "CONSOLIDATED",
        "CONSOLIDATED": "CONSOLIDATED",
        "RIENG": "SEPARATE",
        "CONG_TY_ME": "SEPARATE",
        "SEPARATE": "SEPARATE",
    }
    return aliases.get(normalized, normalized)


def _normalize_statement_type(value: Any) -> str | None:
    normalized = _normalized_token(value)
    aliases = {
        "BALANCE_SHEET": "BALANCE_SHEET",
        "STATEMENT_OF_FINANCIAL_POSITION": "BALANCE_SHEET",
        "INCOME_STATEMENT": "INCOME_STATEMENT",
        "STATEMENT_OF_INCOME": "INCOME_STATEMENT",
        "CASH_FLOW": "CASH_FLOW",
        "CASH_FLOW_STATEMENT": "CASH_FLOW",
        "NOTES": "NOTES",
        "REVIEW_REPORT": "REVIEW_REPORT",
        "MANAGEMENT_REPORT": "MANAGEMENT_REPORT",
        "TABLE_OF_CONTENTS": "TABLE_OF_CONTENTS",
        "CORPORATE_INFORMATION": "CORPORATE_INFORMATION",
    }
    return aliases.get(normalized, normalized)


def _normalize_date(value: Any) -> str | None:
    if value is None:
        return None
    try:
        return date.fromisoformat(str(value).strip()).isoformat()
    except ValueError:
        return None


def _period_from_label(label: str, *, reporting: bool) -> dict[str, str] | None:
    normalized = label.strip().upper()
    quarter = re.fullmatch(r"((?:19|20)\d{2})-Q([1-4])", normalized)
    if quarter:
        year, number = map(int, quarter.groups())
        start_month = 1 + (number - 1) * 3
        end_month = start_month + 2
        return {
            "type": "QUARTER" if reporting else "RANGE",
            "label": f"{year}-Q{number}",
            "start": f"{year:04d}-{start_month:02d}-01",
            "end": f"{year:04d}-{end_month:02d}-{calendar.monthrange(year, end_month)[1]:02d}",
        }
    half = re.fullmatch(r"((?:19|20)\d{2})-H([12])", normalized)
    if half:
        year, number = map(int, half.groups())
        start_month, end_month = ((1, 6) if number == 1 else (7, 12))
        return {
            "type": "HALF_YEAR" if reporting else "RANGE",
            "label": f"{year}-H{number}",
            "start": f"{year:04d}-{start_month:02d}-01",
            "end": f"{year:04d}-{end_month:02d}-{calendar.monthrange(year, end_month)[1]:02d}",
        }
    if re.fullmatch(r"(?:19|20)\d{2}", normalized):
        year = int(normalized)
        return {
            "type": "YEAR",
            "label": normalized,
            "start": f"{year:04d}-01-01",
            "end": f"{year:04d}-12-31",
        }
    point = _normalize_date(normalized)
    if point:
        return {"type": "POINT_IN_TIME", "label": point, "date": point}
    period_range = re.fullmatch(r"(\d{4}-\d{2}-\d{2})/(\d{4}-\d{2}-\d{2})", normalized)
    if period_range:
        start = _normalize_date(period_range.group(1))
        end = _normalize_date(period_range.group(2))
        if start and end:
            return {"type": "RANGE", "label": f"{start}/{end}", "start": start, "end": end}
    return None


def _normalize_period_type(value: Any) -> str | None:
    normalized = _normalized_token(value)
    aliases = {
        "POINT": "POINT_IN_TIME",
        "POINT_IN_TIME": "POINT_IN_TIME",
        "PERIOD_RANGE": "RANGE",
        "RANGE": "RANGE",
        "QUARTER": "QUARTER",
        "HALF": "HALF_YEAR",
        "HALF_YEAR": "HALF_YEAR",
        "YEAR": "YEAR",
    }
    return aliases.get(normalized, normalized)


def normalize_period(value: Any, *, reporting: bool = False) -> dict[str, str] | None:
    """Canonicalize representation without changing the extracted period type."""
    if isinstance(value, str):
        return _period_from_label(value, reporting=reporting)
    if not isinstance(value, Mapping):
        return None

    raw_label = value.get("label")
    label = str(raw_label).strip().upper() if raw_label is not None else None
    derived = _period_from_label(label, reporting=reporting) if label else None
    explicit_type = _normalize_period_type(value.get("type"))
    period_type = explicit_type or (derived or {}).get("type")
    if period_type is None:
        return None

    result: dict[str, str] = {"type": period_type}
    if label:
        result["label"] = label

    date_value = _normalize_date(value.get("date"))
    start = _normalize_date(value.get("start"))
    end = _normalize_date(value.get("end"))

    # Derived dates are safe only when the explicit semantic type agrees.
    if derived and (explicit_type is None or explicit_type == derived.get("type")):
        date_value = date_value or derived.get("date")
        start = start or derived.get("start")
        end = end or derived.get("end")
        result["label"] = derived.get("label", result.get("label", ""))

    if date_value:
        result["date"] = date_value
    if start:
        result["start"] = start
    if end:
        result["end"] = end
    return result


def period_key(value: Any, *, reporting: bool = False) -> tuple[str, ...] | None:
    """Return semantic identity; period type is always part of the key."""
    period = normalize_period(value, reporting=reporting)
    if not period:
        return None
    period_type = period["type"]
    if period_type == "POINT_IN_TIME":
        return (period_type, period["date"]) if period.get("date") else None
    if period_type in {"RANGE", "QUARTER", "HALF_YEAR", "YEAR"}:
        if period.get("start") and period.get("end"):
            return period_type, period["start"], period["end"]
        if period.get("label"):
            return period_type, "LABEL", period["label"]
    return None


def normalize_provenance(value: Any) -> dict[str, Any]:
    """Normalize exactly the five official provenance fields."""
    provenance = value if isinstance(value, Mapping) else {}
    raw_evidence = provenance.get("evidence_periods")
    evidence_values = raw_evidence if isinstance(raw_evidence, list) else []
    return {
        "company": _normalize_company(provenance.get("company")),
        "reporting_period": normalize_period(provenance.get("reporting_period"), reporting=True),
        "evidence_periods": [
            period for item in evidence_values
            if (period := normalize_period(item, reporting=False)) is not None
        ],
        "scope": _normalize_scope(provenance.get("scope")),
        "statement_type": _normalize_statement_type(provenance.get("statement_type")),
    }


def field_compatibility(field: str, query_value: Any, candidate_value: Any) -> float:
    """Compute the shared m_f(q, e) value in [0, 1]."""
    if field in {"company", "scope", "statement_type"}:
        return 1.0 if query_value is not None and query_value == candidate_value else 0.0
    if field == "reporting_period":
        query_key = period_key(query_value, reporting=True)
        candidate_key = period_key(candidate_value, reporting=True)
        return 1.0 if query_key is not None and query_key == candidate_key else 0.0
    if field == "evidence_periods":
        query_keys = {
            key for item in (query_value or [])
            if (key := period_key(item, reporting=False)) is not None
        }
        candidate_keys = {
            key for item in (candidate_value or [])
            if (key := period_key(item, reporting=False)) is not None
        }
        if not query_keys:
            return 0.0
        return len(query_keys & candidate_keys) / len(query_keys)
    raise ValueError(f"Unsupported provenance field: {field}")


def compute_field_matches(
    query_provenance: Any,
    candidate_provenance: Any,
    required_fields: Iterable[str],
) -> dict[str, float]:
    """Compute all required matches once for use by both downstream methods."""
    fields = list(required_fields)
    if not fields or len(fields) != len(set(fields)):
        raise ValueError("required_fields must be a non-empty list without duplicates")
    unknown = [field for field in fields if field not in PROVENANCE_FIELDS]
    if unknown:
        raise ValueError(f"Unsupported required provenance fields: {unknown}")

    query = normalize_provenance(query_provenance)
    candidate = normalize_provenance(candidate_provenance)
    for field in fields:
        if query[field] is None or (field == "evidence_periods" and not query[field]):
            raise ValueError(f"Query is missing required provenance field: {field}")
    return {
        field: field_compatibility(field, query[field], candidate[field])
        for field in fields
    }


def compute_provenance_score(
    field_matches: Mapping[str, float],
    field_weights: Mapping[str, float],
) -> float:
    """Return the weighted mean over only the supplied required fields."""
    if not field_matches:
        raise ValueError("field_matches must not be empty")
    weights = {field: float(field_weights.get(field, 1.0)) for field in field_matches}
    if any(weight < 0 for weight in weights.values()) or sum(weights.values()) <= 0:
        raise ValueError("Provenance field weights must be non-negative with a positive sum")
    return sum(weights[field] * float(score) for field, score in field_matches.items()) / sum(weights.values())


def build_extracted_candidate_provenance(candidate: Mapping[str, Any]) -> dict[str, Any]:
    """Adapt only machine provenance already stored in one frozen candidate."""
    metadata = candidate.get("document_metadata")
    metadata = metadata if isinstance(metadata, Mapping) else {}
    context = candidate.get("context")
    context = context if isinstance(context, Mapping) else {}
    reporting_period = metadata.get("reporting_period_detail")
    if not isinstance(reporting_period, (Mapping, str)):
        reporting_period = metadata.get("reporting_period")
    evidence_periods = context.get("evidence_periods")
    return {
        "company": metadata.get("company"),
        "reporting_period": reporting_period,
        "evidence_periods": evidence_periods if isinstance(evidence_periods, list) else [],
        "scope": metadata.get("scope"),
        "statement_type": context.get("statement_type"),
    }


def load_gold_candidate_provenance(path: Path) -> dict[str, dict[str, Any]]:
    """Load only completed human candidate provenance, keyed by chunk_id."""
    lookup: dict[str, dict[str, Any]] = {}
    seen: set[str] = set()
    for index, row in enumerate(read_jsonl(path), 1):
        chunk_id = row.get("chunk_id")
        if not isinstance(chunk_id, str) or not chunk_id:
            raise ValueError(f"Invalid chunk_id in {path} record {index}")
        if chunk_id in seen:
            raise ValueError(f"Duplicate chunk_id in {path}: {chunk_id}")
        seen.add(chunk_id)
        provenance = row.get("gold_provenance")
        if row.get("annotation_status") == "ANNOTATED" and isinstance(provenance, dict):
            statement_type = provenance.get("statement_type")
            if statement_type not in STATEMENT_TYPES:
                raise ValueError(
                    "Invalid Gold statement_type for "
                    f"chunk_id={chunk_id}: {statement_type!r}; "
                    f"expected one of {sorted(STATEMENT_TYPES)}"
                )
            lookup[chunk_id] = provenance
    return lookup


def ensure_gold_provenance_available(
    frozen_pool: Iterable[Mapping[str, Any]],
    lookup: Mapping[str, Mapping[str, Any]],
) -> None:
    """Fail before ranking if any distinct frozen chunk lacks completed Gold."""
    ordered_chunk_ids: list[str] = []
    seen: set[str] = set()
    for query_row in frozen_pool:
        for candidate in query_row.get("candidates") or []:
            chunk_id = candidate.get("chunk_id")
            if isinstance(chunk_id, str) and chunk_id not in seen:
                ordered_chunk_ids.append(chunk_id)
                seen.add(chunk_id)
    missing = [chunk_id for chunk_id in ordered_chunk_ids if chunk_id not in lookup]
    if missing:
        examples = ", ".join(missing[:8])
        raise GoldProvenanceUnavailableError(
            "Cannot run gold provenance mode: "
            f"{len(missing)} frozen candidate chunks do not have completed gold provenance annotations. "
            f"Examples: {examples}"
        )


def resolve_candidate_provenance(
    candidate: Mapping[str, Any],
    provenance_mode: str,
    gold_lookup: Mapping[str, Mapping[str, Any]] | None = None,
) -> dict[str, Any]:
    """Resolve one candidate from exactly the source selected by the mode."""
    if provenance_mode == "extracted":
        return build_extracted_candidate_provenance(candidate)
    if provenance_mode == "gold":
        chunk_id = candidate.get("chunk_id")
        provenance = (gold_lookup or {}).get(str(chunk_id))
        if provenance is None:
            raise GoldProvenanceUnavailableError(
                f"Gold provenance unavailable for chunk_id={chunk_id}"
            )
        return dict(provenance)
    raise ValueError(f"Unsupported provenance_mode: {provenance_mode}")


def query_provenance_specification(query_row: Mapping[str, Any]) -> tuple[dict[str, Any], list[str]]:
    """Return fixed Gold query provenance and its query-specific required fields."""
    provenance = query_row.get("gold_query_provenance")
    required_fields = query_row.get("required_fields")
    if not isinstance(provenance, dict):
        raise ValueError(f"Query {query_row.get('query_id')} has no gold_query_provenance")
    if not isinstance(required_fields, list) or not all(isinstance(field, str) for field in required_fields):
        raise ValueError(f"Query {query_row.get('query_id')} has invalid required_fields")
    return provenance, list(required_fields)
