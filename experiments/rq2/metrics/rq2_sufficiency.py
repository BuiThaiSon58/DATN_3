"""Reusable, fail-closed evidence sufficiency metrics for RQ2.

The core functions in this module are deterministic and do not read Gold or
ranking files.  Input adapters accept already-loaded records so callers must
make file selection and official-evaluation authorization explicit.
"""

from __future__ import annotations

import json
from collections.abc import Iterable, Mapping, Sequence
from pathlib import Path
from typing import Any


class RQ2ValidationError(ValueError):
    """Raised when an RQ2 metric input violates the evaluation contract."""


class UnresolvedSupportError(RQ2ValidationError):
    """Raised when a required unit has ``support_sets = null``."""


class OfficialEvaluationBlockedError(RQ2ValidationError):
    """Raised when the RQ2 manifest has not authorized official evaluation."""


def _require_id(value: Any, label: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise RQ2ValidationError(f"{label} must be a non-empty string, got {value!r}")
    return value


def validate_k(k: int) -> None:
    """Validate a cutoff; booleans are rejected even though bool subclasses int."""
    if type(k) is not int or k <= 0:
        raise RQ2ValidationError(f"k must be a positive integer, got {k!r}")


def _validate_unique_ids(values: Sequence[str], label: str) -> tuple[str, ...]:
    if isinstance(values, (str, bytes)) or not isinstance(values, Sequence):
        raise RQ2ValidationError(f"{label} must be a sequence of IDs")
    normalized = tuple(_require_id(value, f"{label} item") for value in values)
    if len(normalized) != len(set(normalized)):
        raise RQ2ValidationError(f"{label} contains duplicate IDs")
    return normalized


def validate_ranking_ids(
    ranking_ids: Sequence[str],
    *,
    allowed_chunk_ids: Iterable[str] | None = None,
    label: str = "ranking",
) -> tuple[str, ...]:
    """Validate ranking identity, uniqueness and optional pool membership."""
    ranking = _validate_unique_ids(ranking_ids, label)
    if allowed_chunk_ids is not None:
        allowed = set(allowed_chunk_ids)
        outside = [chunk_id for chunk_id in ranking if chunk_id not in allowed]
        if outside:
            raise RQ2ValidationError(
                f"{label} contains chunks outside its frozen pool: {outside[:5]}"
            )
    return ranking


def validate_support_sets(
    support_sets: Sequence[Sequence[str]] | None,
    *,
    allowed_chunk_ids: Iterable[str] | None = None,
    label: str = "support_sets",
) -> tuple[tuple[str, ...], ...]:
    """Validate AND/OR support sets while preserving ``null`` versus ``[]``.

    ``None`` is unresolved and raises :class:`UnresolvedSupportError`.
    An empty outer list is valid and means that no complete support set exists
    in the frozen candidate pool.
    """
    if support_sets is None:
        raise UnresolvedSupportError(f"{label} is unresolved (null)")
    if isinstance(support_sets, (str, bytes)) or not isinstance(support_sets, Sequence):
        raise RQ2ValidationError(f"{label} must be a list of support sets or null")

    allowed = set(allowed_chunk_ids) if allowed_chunk_ids is not None else None
    normalized: list[tuple[str, ...]] = []
    canonical_groups: set[frozenset[str]] = set()
    for group_index, group in enumerate(support_sets, 1):
        group_label = f"{label}[{group_index}]"
        if isinstance(group, (str, bytes)) or not isinstance(group, Sequence):
            raise RQ2ValidationError(f"{group_label} must be a non-empty list of chunk IDs")
        chunks = _validate_unique_ids(group, group_label)
        if not chunks:
            raise RQ2ValidationError(f"{group_label} must not be empty")
        if allowed is not None:
            outside = [chunk_id for chunk_id in chunks if chunk_id not in allowed]
            if outside:
                raise RQ2ValidationError(
                    f"{group_label} contains chunks outside its frozen pool: {outside}"
                )
        canonical = frozenset(chunks)
        if canonical in canonical_groups:
            raise RQ2ValidationError(f"{label} contains a duplicate alternative set")
        canonical_groups.add(canonical)
        normalized.append(chunks)
    return tuple(normalized)


def is_unit_covered(
    support_sets: Sequence[Sequence[str]] | None,
    top_k_ids: Sequence[str],
) -> bool:
    """Return whether at least one complete AND-set is present in Top-k."""
    groups = validate_support_sets(support_sets)
    selected = set(validate_ranking_ids(top_k_ids, label="top_k_ids"))
    return any(set(group).issubset(selected) for group in groups)


def _canonical_period(period: Mapping[str, Any], label: str) -> tuple[str, ...]:
    """Return the identity of a temporal period without trusting its display label."""
    if not isinstance(period, Mapping):
        raise RQ2ValidationError(f"{label} must be an object")
    period_type = _require_id(period.get("type"), f"{label}.type").upper()
    if period_type in {"RANGE", "YEAR"}:
        start = _require_id(period.get("start"), f"{label}.start")
        end = _require_id(period.get("end"), f"{label}.end")
        return period_type, start, end
    if period_type in {"POINT", "POINT_IN_TIME"}:
        date = period.get("date") or period.get("end") or period.get("start")
        return "POINT", _require_id(date, f"{label}.date")
    raise RQ2ValidationError(f"{label}.type is unsupported: {period_type!r}")


def _normalize_value_mapping(
    mapping: Mapping[str, Any], label: str
) -> dict[str, Any]:
    if not isinstance(mapping, Mapping):
        raise RQ2ValidationError(f"{label} must be an object")
    value_index = mapping.get("value_index")
    if type(value_index) is not int or value_index < 0:
        raise RQ2ValidationError(f"{label}.value_index must be a non-negative integer")
    raw_value = _require_id(mapping.get("raw_value"), f"{label}.raw_value")
    period = mapping.get("period", mapping.get("required_period"))
    canonical = _canonical_period(period, f"{label}.period")
    return {
        "value_index": value_index,
        "raw_value": raw_value,
        "period": dict(period),
        "canonical_period": canonical,
    }


def _validate_effective_mappings(
    mappings: Sequence[Mapping[str, Any]] | None,
    label: str,
) -> dict[int, dict[str, Any]]:
    if mappings is None:
        return {}
    if isinstance(mappings, (str, bytes)) or not isinstance(mappings, Sequence):
        raise RQ2ValidationError(f"{label} must be a sequence of value mappings")
    result: dict[int, dict[str, Any]] = {}
    for index, mapping in enumerate(mappings, 1):
        normalized = _normalize_value_mapping(mapping, f"{label}[{index}]")
        value_index = normalized["value_index"]
        if value_index in result:
            raise RQ2ValidationError(f"{label} contains duplicate value_index {value_index}")
        result[value_index] = normalized
    return result


def _condition_is_satisfied(
    condition: Mapping[str, Any],
    effective_mappings_by_chunk: Mapping[str, Sequence[Mapping[str, Any]]],
) -> bool:
    if condition.get("condition_type") != "VALUE_PERIOD_MAPPING":
        raise RQ2ValidationError(
            f"unsupported source eligibility condition: {condition.get('condition_type')!r}"
        )
    chunk_id = _require_id(condition.get("chunk_id"), "condition.chunk_id")
    claims = condition.get("required_value_claims")
    if not isinstance(claims, list) or not claims:
        raise RQ2ValidationError("condition.required_value_claims must be non-empty")
    actual = _validate_effective_mappings(
        effective_mappings_by_chunk.get(chunk_id), f"{chunk_id}.effective_mappings"
    )
    seen: set[int] = set()
    for claim_index, claim in enumerate(claims, 1):
        required = _normalize_value_mapping(claim, f"required_value_claims[{claim_index}]")
        value_index = required["value_index"]
        if value_index in seen:
            raise RQ2ValidationError(
                f"required_value_claims contains duplicate value_index {value_index}"
            )
        seen.add(value_index)
        observed = actual.get(value_index)
        if observed is None:
            return False
        if observed["raw_value"] != required["raw_value"]:
            return False
        if observed["canonical_period"] != required["canonical_period"]:
            return False
    return True


def is_source_set_effective(
    source_set: Mapping[str, Any],
    top_k_ids: Sequence[str],
    effective_mappings_by_chunk: Mapping[str, Sequence[Mapping[str, Any]]],
) -> bool:
    """Return whether a source-eligible set is selected and reconstructed correctly."""
    if not isinstance(source_set, Mapping):
        raise RQ2ValidationError("source_set must be an object")
    if source_set.get("source_verified") is not True:
        raise RQ2ValidationError("source_set.source_verified must be true")
    if source_set.get("source_eligible") is not True:
        raise RQ2ValidationError("source_set.source_eligible must be true")
    chunks = _validate_unique_ids(source_set.get("chunk_ids"), "source_set.chunk_ids")
    if not chunks:
        raise RQ2ValidationError("source_set.chunk_ids must not be empty")
    selected = set(validate_ranking_ids(top_k_ids, label="top_k_ids"))
    if not set(chunks).issubset(selected):
        return False
    conditions = source_set.get("conditions")
    if not isinstance(conditions, list) or not conditions:
        raise RQ2ValidationError("source_set.conditions must be non-empty")
    condition_chunks: set[str] = set()
    for condition in conditions:
        if not isinstance(condition, Mapping):
            raise RQ2ValidationError("source_set condition must be an object")
        chunk_id = _require_id(condition.get("chunk_id"), "condition.chunk_id")
        if chunk_id not in chunks:
            raise RQ2ValidationError("source_set condition references a chunk outside its set")
        if chunk_id in condition_chunks:
            raise RQ2ValidationError("source_set contains duplicate conditions for one chunk")
        condition_chunks.add(chunk_id)
        if not _condition_is_satisfied(condition, effective_mappings_by_chunk):
            return False
    return True


def is_unit_usable(
    representation_support_sets: Sequence[Sequence[str]] | None,
    source_eligible_sets: Sequence[Mapping[str, Any]],
    top_k_ids: Sequence[str],
    effective_mappings_by_chunk: Mapping[str, Sequence[Mapping[str, Any]]],
) -> bool:
    """Evaluate REPRESENTATION_FULL OR method-dependent EFFECTIVE_FULL support."""
    if is_unit_covered(representation_support_sets, top_k_ids):
        return True
    if isinstance(source_eligible_sets, (str, bytes)) or not isinstance(
        source_eligible_sets, Sequence
    ):
        raise RQ2ValidationError("source_eligible_sets must be a sequence")
    return any(
        is_source_set_effective(source_set, top_k_ids, effective_mappings_by_chunk)
        for source_set in source_eligible_sets
    )


def compute_query_usable_coverage_at_k(
    required_unit_ids: Sequence[str],
    representation_sets_by_unit: Mapping[str, Sequence[Sequence[str]] | None],
    source_sets_by_unit: Mapping[str, Sequence[Mapping[str, Any]]],
    ranking_ids: Sequence[str],
    k: int,
    effective_mappings_by_chunk: Mapping[str, Sequence[Mapping[str, Any]]],
) -> float:
    """Return coverage after conditional source reconstruction by one method."""
    validate_k(k)
    units = _validate_query_units(required_unit_ids, representation_sets_by_unit)
    extras = sorted(set(source_sets_by_unit) - set(units))
    if extras:
        raise RQ2ValidationError(
            f"source eligibility contains unknown units: {extras}"
        )
    top_k = validate_ranking_ids(ranking_ids)[:k]
    covered = sum(
        is_unit_usable(
            representation_sets_by_unit[unit_id],
            source_sets_by_unit.get(unit_id, ()),
            top_k,
            effective_mappings_by_chunk,
        )
        for unit_id in units
    )
    return covered / len(units)


def compute_query_usable_sufficiency_at_k(
    required_unit_ids: Sequence[str],
    representation_sets_by_unit: Mapping[str, Sequence[Sequence[str]] | None],
    source_sets_by_unit: Mapping[str, Sequence[Mapping[str, Any]]],
    ranking_ids: Sequence[str],
    k: int,
    effective_mappings_by_chunk: Mapping[str, Sequence[Mapping[str, Any]]],
) -> int:
    return int(
        compute_query_usable_coverage_at_k(
            required_unit_ids,
            representation_sets_by_unit,
            source_sets_by_unit,
            ranking_ids,
            k,
            effective_mappings_by_chunk,
        )
        == 1.0
    )


def _validate_query_units(
    required_unit_ids: Sequence[str],
    support_sets_by_unit: Mapping[str, Sequence[Sequence[str]] | None],
) -> tuple[str, ...]:
    units = _validate_unique_ids(required_unit_ids, "required_unit_ids")
    if not units:
        raise RQ2ValidationError("eligible query must contain at least one required unit")
    missing = [unit_id for unit_id in units if unit_id not in support_sets_by_unit]
    if missing:
        raise RQ2ValidationError(f"missing support mapping for required units: {missing}")
    extras = sorted(set(support_sets_by_unit) - set(units))
    if extras:
        raise RQ2ValidationError(f"support mapping contains unknown units: {extras}")
    return units


def compute_query_coverage_at_k(
    required_unit_ids: Sequence[str],
    support_sets_by_unit: Mapping[str, Sequence[Sequence[str]] | None],
    ranking_ids: Sequence[str],
    k: int,
) -> float:
    """Return fully covered required units divided by all required units."""
    validate_k(k)
    units = _validate_query_units(required_unit_ids, support_sets_by_unit)
    ranking = validate_ranking_ids(ranking_ids)
    top_k = ranking[:k]
    covered = sum(is_unit_covered(support_sets_by_unit[unit_id], top_k) for unit_id in units)
    return covered / len(units)


def compute_query_sufficiency_at_k(
    required_unit_ids: Sequence[str],
    support_sets_by_unit: Mapping[str, Sequence[Sequence[str]] | None],
    ranking_ids: Sequence[str],
    k: int,
) -> int:
    """Return one only when every required unit is fully covered at k."""
    return int(
        compute_query_coverage_at_k(
            required_unit_ids, support_sets_by_unit, ranking_ids, k
        )
        == 1.0
    )


def compute_pool_sufficiency(
    required_unit_ids: Sequence[str],
    support_sets_by_unit: Mapping[str, Sequence[Sequence[str]] | None],
    pool_ids: Sequence[str],
) -> int:
    """Return whether the complete frozen pool can cover every required unit."""
    units = _validate_query_units(required_unit_ids, support_sets_by_unit)
    pool = validate_ranking_ids(pool_ids, label="candidate_pool")
    return int(all(is_unit_covered(support_sets_by_unit[unit_id], pool) for unit_id in units))


def compute_first_sufficient_rank(
    required_unit_ids: Sequence[str],
    support_sets_by_unit: Mapping[str, Sequence[Sequence[str]] | None],
    ranking_ids: Sequence[str],
) -> int | None:
    """Return the smallest prefix that is sufficient, or None when none is."""
    units = _validate_query_units(required_unit_ids, support_sets_by_unit)
    ranking = validate_ranking_ids(ranking_ids)
    # Validate every support mapping even when the ranking is empty.
    for unit_id in units:
        validate_support_sets(support_sets_by_unit[unit_id], label=f"{unit_id}.support_sets")
    for k in range(1, len(ranking) + 1):
        if compute_query_sufficiency_at_k(units, support_sets_by_unit, ranking, k):
            return k
    return None


def validate_official_evaluation_ready(
    manifest: Mapping[str, Any] | None,
    *,
    eligible_query_ids: Sequence[str] | None = None,
    excluded_query_ids: Sequence[str] | None = None,
) -> None:
    """Fail closed unless the RQ2 release explicitly authorizes evaluation."""
    if not isinstance(manifest, Mapping):
        raise OfficialEvaluationBlockedError("official evaluation requires an RQ2 manifest")
    required_true = (
        "query_requirements_final",
        "exclusions_final",
        "support_mapping_final",
        "evaluation_ready",
        "whole_RQ2_gold_final",
    )
    blocked = [field for field in required_true if manifest.get(field) is not True]
    if blocked:
        raise OfficialEvaluationBlockedError(
            "official RQ2 evaluation is blocked; manifest flags are not true: "
            + ", ".join(blocked)
        )
    if eligible_query_ids is not None and "eligible_query_ids" in manifest:
        expected = set(_validate_unique_ids(eligible_query_ids, "eligible_query_ids"))
        actual = set(_validate_unique_ids(manifest["eligible_query_ids"], "manifest.eligible_query_ids"))
        if actual != expected:
            raise OfficialEvaluationBlockedError("manifest eligible query set does not match inputs")
    if excluded_query_ids is not None and "excluded_query_ids" in manifest:
        expected = set(_validate_unique_ids(excluded_query_ids, "excluded_query_ids"))
        actual = set(_validate_unique_ids(manifest["excluded_query_ids"], "manifest.excluded_query_ids"))
        if actual != expected:
            raise OfficialEvaluationBlockedError("manifest exclusion set does not match inputs")


def validate_official_usable_evaluation_ready(
    manifest: Mapping[str, Any] | None,
    *,
    eligible_query_ids: Sequence[str] | None = None,
    excluded_query_ids: Sequence[str] | None = None,
) -> None:
    """Apply the original gate plus explicit authorization for source-aware metrics."""
    validate_official_evaluation_ready(
        manifest,
        eligible_query_ids=eligible_query_ids,
        excluded_query_ids=excluded_query_ids,
    )
    assert manifest is not None
    required_true = ("source_eligibility_final", "usable_evaluation_ready")
    blocked = [field for field in required_true if manifest.get(field) is not True]
    if blocked:
        raise OfficialEvaluationBlockedError(
            "official usable-support evaluation is blocked; manifest flags are not true: "
            + ", ".join(blocked)
        )


def validate_evaluation_inputs(
    *,
    method: str,
    ks: Sequence[int],
    eligible_query_ids: Sequence[str],
    excluded_query_ids: Sequence[str],
    required_units_by_query: Mapping[str, Sequence[str]],
    support_sets_by_query_unit: Mapping[tuple[str, str], Sequence[Sequence[str]] | None],
    rankings_by_query: Mapping[str, Sequence[str]],
    candidate_pools_by_query: Mapping[str, Sequence[str]],
    official_evaluation: bool = False,
    official_manifest: Mapping[str, Any] | None = None,
    expected_pool_size: int | None = None,
) -> dict[str, Any]:
    """Validate a normalized evaluation bundle without mutating it."""
    _require_id(method, "method")
    cutoffs = _validate_unique_ks(ks)
    eligible = _validate_unique_ids(eligible_query_ids, "eligible_query_ids")
    excluded = _validate_unique_ids(excluded_query_ids, "excluded_query_ids")
    overlap = sorted(set(eligible) & set(excluded))
    if overlap:
        raise RQ2ValidationError(f"eligible and excluded query sets overlap: {overlap}")
    if not eligible:
        raise RQ2ValidationError("eligible query population must not be empty")
    if expected_pool_size is not None:
        validate_k(expected_pool_size)

    if official_evaluation:
        validate_official_evaluation_ready(
            official_manifest,
            eligible_query_ids=eligible,
            excluded_query_ids=excluded,
        )

    eligible_set = set(eligible)
    excluded_set = set(excluded)
    for label, mapping in (
        ("required_units_by_query", required_units_by_query),
        ("rankings_by_query", rankings_by_query),
        ("candidate_pools_by_query", candidate_pools_by_query),
    ):
        missing = sorted(eligible_set - set(mapping))
        extras = sorted(set(mapping) - eligible_set - excluded_set)
        if missing:
            raise RQ2ValidationError(f"{label} is missing eligible queries: {missing}")
        if extras:
            raise RQ2ValidationError(f"{label} contains unknown queries: {extras}")

    required_keys: set[tuple[str, str]] = set()
    for query_id in eligible:
        units = _validate_unique_ids(
            required_units_by_query[query_id], f"{query_id}.required_units"
        )
        if not units:
            raise RQ2ValidationError(f"eligible query {query_id} has no required units")
        pool = validate_ranking_ids(
            candidate_pools_by_query[query_id], label=f"{query_id}.candidate_pool"
        )
        if expected_pool_size is not None and len(pool) != expected_pool_size:
            raise RQ2ValidationError(
                f"{query_id}.candidate_pool has {len(pool)} chunks; expected {expected_pool_size}"
            )
        validate_ranking_ids(
            rankings_by_query[query_id],
            allowed_chunk_ids=pool,
            label=f"{query_id}.ranking",
        )
        for unit_id in units:
            key = (query_id, unit_id)
            required_keys.add(key)
            if key not in support_sets_by_query_unit:
                raise RQ2ValidationError(f"missing support mapping for {query_id}/{unit_id}")
            validate_support_sets(
                support_sets_by_query_unit[key],
                allowed_chunk_ids=pool,
                label=f"{query_id}/{unit_id}.support_sets",
            )

    extra_support = sorted(set(support_sets_by_query_unit) - required_keys)
    if extra_support:
        raise RQ2ValidationError(f"support mapping contains unknown query/unit keys: {extra_support}")

    return {
        "status": "PASS",
        "official_evaluation": official_evaluation,
        "official_gate": "PASS" if official_evaluation else "NOT_REQUESTED",
        "method": method,
        "ks": list(cutoffs),
        "eligible_query_count": len(eligible),
        "excluded_query_count": len(excluded),
        "required_unit_count": len(required_keys),
    }


def _validate_unique_ks(ks: Sequence[int]) -> tuple[int, ...]:
    if isinstance(ks, (str, bytes)) or not isinstance(ks, Sequence) or not ks:
        raise RQ2ValidationError("ks must be a non-empty sequence")
    cutoffs = tuple(ks)
    for k in cutoffs:
        validate_k(k)
    if len(cutoffs) != len(set(cutoffs)):
        raise RQ2ValidationError("ks contains duplicate cutoffs")
    return cutoffs


def _support_by_unit_for_query(
    query_id: str,
    unit_ids: Sequence[str],
    support_sets_by_query_unit: Mapping[tuple[str, str], Sequence[Sequence[str]] | None],
) -> dict[str, Sequence[Sequence[str]] | None]:
    return {
        unit_id: support_sets_by_query_unit[(query_id, unit_id)]
        for unit_id in unit_ids
    }


def _mean_or_none(values: Sequence[float | int]) -> float | None:
    return round(sum(values) / len(values), 12) if values else None


def aggregate_rq2_metrics(
    *,
    method: str,
    ks: Sequence[int],
    eligible_query_ids: Sequence[str],
    excluded_query_ids: Sequence[str],
    required_units_by_query: Mapping[str, Sequence[str]],
    support_sets_by_query_unit: Mapping[tuple[str, str], Sequence[Sequence[str]] | None],
    rankings_by_query: Mapping[str, Sequence[str]],
    candidate_pools_by_query: Mapping[str, Sequence[str]],
    official_evaluation: bool = False,
    official_manifest: Mapping[str, Any] | None = None,
    expected_pool_size: int | None = None,
) -> dict[str, Any]:
    """Compute per-query and macro RQ2 metrics for normalized inputs.

    The function is method-agnostic.  Short rankings are evaluated as-is and
    never backfilled from the candidate pool.
    """
    validation_report = validate_evaluation_inputs(
        method=method,
        ks=ks,
        eligible_query_ids=eligible_query_ids,
        excluded_query_ids=excluded_query_ids,
        required_units_by_query=required_units_by_query,
        support_sets_by_query_unit=support_sets_by_query_unit,
        rankings_by_query=rankings_by_query,
        candidate_pools_by_query=candidate_pools_by_query,
        official_evaluation=official_evaluation,
        official_manifest=official_manifest,
        expected_pool_size=expected_pool_size,
    )
    cutoffs = tuple(validation_report["ks"])
    eligible = tuple(eligible_query_ids)

    pool_rows: list[dict[str, Any]] = []
    pool_sufficient_ids: list[str] = []
    query_support: dict[str, dict[str, Sequence[Sequence[str]] | None]] = {}
    first_sufficient: dict[str, int | None] = {}
    for query_id in eligible:
        unit_ids = tuple(required_units_by_query[query_id])
        support = _support_by_unit_for_query(
            query_id, unit_ids, support_sets_by_query_unit
        )
        query_support[query_id] = support
        pool_ids = tuple(candidate_pools_by_query[query_id])
        covered_in_pool = sum(
            is_unit_covered(support[unit_id], pool_ids) for unit_id in unit_ids
        )
        pool_sufficient = int(covered_in_pool == len(unit_ids))
        if pool_sufficient:
            pool_sufficient_ids.append(query_id)
        ranking = tuple(rankings_by_query[query_id])
        first_sufficient[query_id] = compute_first_sufficient_rank(
            unit_ids, support, ranking
        )
        pool_rows.append(
            {
                "query_id": query_id,
                "required_unit_count": len(unit_ids),
                "pool_covered_unit_count": covered_in_pool,
                "pool_coverage": round(covered_in_pool / len(unit_ids), 12),
                "pool_sufficient": pool_sufficient,
                "first_sufficient_rank": first_sufficient[query_id],
            }
        )

    per_query_metrics: list[dict[str, Any]] = []
    for query_id in eligible:
        unit_ids = tuple(required_units_by_query[query_id])
        support = query_support[query_id]
        ranking = tuple(rankings_by_query[query_id])
        pool_sufficient = int(query_id in pool_sufficient_ids)
        for k in cutoffs:
            top_k = ranking[:k]
            covered_unit_count = sum(
                is_unit_covered(support[unit_id], top_k) for unit_id in unit_ids
            )
            coverage = covered_unit_count / len(unit_ids)
            per_query_metrics.append(
                {
                    "query_id": query_id,
                    "method": method,
                    "k": k,
                    "required_unit_count": len(unit_ids),
                    "covered_unit_count": covered_unit_count,
                    "coverage_at_k": round(coverage, 12),
                    "sufficiency_at_k": int(coverage == 1.0),
                    "pool_sufficient": pool_sufficient,
                    "first_sufficient_rank": first_sufficient[query_id],
                }
            )

    aggregate_metrics: list[dict[str, Any]] = []
    populations = {
        "ALL_ELIGIBLE": set(eligible),
        "POOL_SUFFICIENT_ONLY": set(pool_sufficient_ids),
    }
    for k in cutoffs:
        rows_at_k = [row for row in per_query_metrics if row["k"] == k]
        for population, query_ids in populations.items():
            rows = [row for row in rows_at_k if row["query_id"] in query_ids]
            aggregate_metrics.append(
                {
                    "method": method,
                    "k": k,
                    "population": population,
                    "query_count": len(rows),
                    "macro_coverage_at_k": _mean_or_none(
                        [row["coverage_at_k"] for row in rows]
                    ),
                    "sufficiency_rate_at_k": _mean_or_none(
                        [row["sufficiency_at_k"] for row in rows]
                    ),
                }
            )

    return {
        "per_query_metrics": per_query_metrics,
        "aggregate_metrics": aggregate_metrics,
        "pool_diagnostics": {
            "query_count": len(eligible),
            "pool_sufficient_query_count": len(pool_sufficient_ids),
            "pool_insufficient_query_count": len(eligible) - len(pool_sufficient_ids),
            "pool_sufficiency_rate": round(len(pool_sufficient_ids) / len(eligible), 12),
            "per_query": pool_rows,
        },
        "validation_report": validation_report,
    }


def aggregate_usable_rq2_metrics(
    *,
    method: str,
    ks: Sequence[int],
    eligible_query_ids: Sequence[str],
    excluded_query_ids: Sequence[str],
    required_units_by_query: Mapping[str, Sequence[str]],
    representation_sets_by_query_unit: Mapping[
        tuple[str, str], Sequence[Sequence[str]] | None
    ],
    source_sets_by_query_unit: Mapping[tuple[str, str], Sequence[Mapping[str, Any]]],
    rankings_by_query: Mapping[str, Sequence[str]],
    candidate_pools_by_query: Mapping[str, Sequence[str]],
    effective_mappings_by_chunk: Mapping[str, Sequence[Mapping[str, Any]]],
    official_evaluation: bool = False,
    official_manifest: Mapping[str, Any] | None = None,
    expected_pool_size: int | None = None,
) -> dict[str, Any]:
    """Compute representation-aware plus conditional source-recovery metrics."""
    validation = validate_evaluation_inputs(
        method=method,
        ks=ks,
        eligible_query_ids=eligible_query_ids,
        excluded_query_ids=excluded_query_ids,
        required_units_by_query=required_units_by_query,
        support_sets_by_query_unit=representation_sets_by_query_unit,
        rankings_by_query=rankings_by_query,
        candidate_pools_by_query=candidate_pools_by_query,
        official_evaluation=False,
        expected_pool_size=expected_pool_size,
    )
    if official_evaluation:
        validate_official_usable_evaluation_ready(
            official_manifest,
            eligible_query_ids=eligible_query_ids,
            excluded_query_ids=excluded_query_ids,
        )
    required_keys = {
        (query_id, unit_id)
        for query_id in eligible_query_ids
        for unit_id in required_units_by_query[query_id]
    }
    extras = sorted(set(source_sets_by_query_unit) - required_keys)
    if extras:
        raise RQ2ValidationError(f"source eligibility has unknown query/unit keys: {extras}")

    per_query: list[dict[str, Any]] = []
    pool_rows: list[dict[str, Any]] = []
    usable_pool_ids: set[str] = set()
    first_usable_rank: dict[str, int | None] = {}
    for query_id in eligible_query_ids:
        units = tuple(required_units_by_query[query_id])
        representation = {
            unit_id: representation_sets_by_query_unit[(query_id, unit_id)]
            for unit_id in units
        }
        source = {
            unit_id: source_sets_by_query_unit.get((query_id, unit_id), ())
            for unit_id in units
        }
        pool_ids = tuple(candidate_pools_by_query[query_id])
        representation_count = sum(
            is_unit_covered(representation[unit_id], pool_ids) for unit_id in units
        )
        usable_count = sum(
            is_unit_usable(
                representation[unit_id],
                source[unit_id],
                pool_ids,
                effective_mappings_by_chunk,
            )
            for unit_id in units
        )
        if usable_count == len(units):
            usable_pool_ids.add(query_id)
        ranking = tuple(rankings_by_query[query_id])
        first = None
        for prefix in range(1, len(ranking) + 1):
            if compute_query_usable_sufficiency_at_k(
                units,
                representation,
                source,
                ranking,
                prefix,
                effective_mappings_by_chunk,
            ):
                first = prefix
                break
        first_usable_rank[query_id] = first
        pool_rows.append(
            {
                "query_id": query_id,
                "required_unit_count": len(units),
                "representation_covered_unit_count": representation_count,
                "usable_covered_unit_count": usable_count,
                "newly_recovered_unit_count": usable_count - representation_count,
                "usable_pool_sufficient": int(usable_count == len(units)),
                "first_usable_sufficient_rank": first,
            }
        )
        for k in validation["ks"]:
            top_k = ranking[:k]
            representation_at_k = sum(
                is_unit_covered(representation[unit_id], top_k) for unit_id in units
            )
            usable_at_k = sum(
                is_unit_usable(
                    representation[unit_id],
                    source[unit_id],
                    top_k,
                    effective_mappings_by_chunk,
                )
                for unit_id in units
            )
            per_query.append(
                {
                    "query_id": query_id,
                    "method": method,
                    "k": k,
                    "required_unit_count": len(units),
                    "representation_covered_unit_count": representation_at_k,
                    "usable_covered_unit_count": usable_at_k,
                    "newly_recovered_unit_count": usable_at_k - representation_at_k,
                    "usable_coverage_at_k": round(usable_at_k / len(units), 12),
                    "usable_sufficiency_at_k": int(usable_at_k == len(units)),
                    "usable_pool_sufficient": int(query_id in usable_pool_ids),
                    "first_usable_sufficient_rank": first,
                }
            )

    aggregate: list[dict[str, Any]] = []
    populations = {
        "ALL_ELIGIBLE": set(eligible_query_ids),
        "USABLE_POOL_SUFFICIENT_ONLY": usable_pool_ids,
    }
    for k in validation["ks"]:
        at_k = [row for row in per_query if row["k"] == k]
        for population, query_ids in populations.items():
            selected = [row for row in at_k if row["query_id"] in query_ids]
            aggregate.append(
                {
                    "method": method,
                    "k": k,
                    "population": population,
                    "query_count": len(selected),
                    "macro_usable_coverage_at_k": _mean_or_none(
                        [row["usable_coverage_at_k"] for row in selected]
                    ),
                    "usable_sufficiency_rate_at_k": _mean_or_none(
                        [row["usable_sufficiency_at_k"] for row in selected]
                    ),
                }
            )
    validation = dict(validation)
    validation.update(
        {
            "official_evaluation": official_evaluation,
            "official_gate": "PASS" if official_evaluation else "NOT_REQUESTED",
            "metric_semantics": "REPRESENTATION_FULL_OR_EFFECTIVE_FULL",
            "source_eligible_set_count": sum(
                len(sets) for sets in source_sets_by_query_unit.values()
            ),
        }
    )
    return {
        "per_query_metrics": per_query,
        "aggregate_metrics": aggregate,
        "pool_diagnostics": {
            "query_count": len(eligible_query_ids),
            "usable_pool_sufficient_query_count": len(usable_pool_ids),
            "usable_pool_insufficient_query_count": len(eligible_query_ids)
            - len(usable_pool_ids),
            "per_query": pool_rows,
        },
        "validation_report": validation,
    }


def read_jsonl_records(path: Path) -> list[dict[str, Any]]:
    """Read JSONL records without selecting any repository path implicitly."""
    records: list[dict[str, Any]] = []
    with path.open("r", encoding="utf-8") as handle:
        for line_number, raw_line in enumerate(handle, 1):
            if not raw_line.strip():
                continue
            try:
                value = json.loads(raw_line)
            except json.JSONDecodeError as exc:
                raise RQ2ValidationError(f"{path}:{line_number}: invalid JSON") from exc
            if not isinstance(value, dict):
                raise RQ2ValidationError(f"{path}:{line_number}: record must be an object")
            records.append(value)
    return records


def normalize_requirements_rows(
    rows: Sequence[Mapping[str, Any]],
) -> dict[str, tuple[str, ...]]:
    """Normalize frozen query requirements to query -> required unit IDs."""
    result: dict[str, tuple[str, ...]] = {}
    for row_number, row in enumerate(rows, 1):
        query_id = _require_id(row.get("query_id"), f"requirements row {row_number}.query_id")
        if query_id in result:
            raise RQ2ValidationError(f"duplicate requirements query_id: {query_id}")
        units = row.get("required_evidence_units")
        if not isinstance(units, list) or not units:
            raise RQ2ValidationError(f"eligible query {query_id} must have required units")
        unit_ids = tuple(
            _require_id(unit.get("unit_id") if isinstance(unit, Mapping) else None,
                        f"{query_id}.required_evidence_units[{index}].unit_id")
            for index, unit in enumerate(units, 1)
        )
        _validate_unique_ids(unit_ids, f"{query_id}.required_unit_ids")
        result[query_id] = unit_ids
    return result


def normalize_exclusion_rows(rows: Sequence[Mapping[str, Any]]) -> tuple[str, ...]:
    """Normalize exclusions to a unique ordered tuple of query IDs."""
    query_ids = tuple(
        _require_id(row.get("query_id"), f"exclusion row {index}.query_id")
        for index, row in enumerate(rows, 1)
    )
    return _validate_unique_ids(query_ids, "excluded_query_ids")


def normalize_support_rows(
    rows: Sequence[Mapping[str, Any]],
    *,
    support_field: str,
) -> dict[tuple[str, str], Sequence[Sequence[str]] | None]:
    """Normalize explicit support rows without guessing the support field."""
    _require_id(support_field, "support_field")
    result: dict[tuple[str, str], Sequence[Sequence[str]] | None] = {}
    for row_number, row in enumerate(rows, 1):
        query_id = _require_id(row.get("query_id"), f"support row {row_number}.query_id")
        unit_id = _require_id(row.get("unit_id"), f"support row {row_number}.unit_id")
        if support_field not in row:
            raise RQ2ValidationError(
                f"support row {row_number} is missing explicit field {support_field!r}"
            )
        key = (query_id, unit_id)
        if key in result:
            raise RQ2ValidationError(f"duplicate support mapping: {query_id}/{unit_id}")
        value = row[support_field]
        validate_support_sets(value, label=f"{query_id}/{unit_id}.{support_field}")
        result[key] = value
    return result


def normalize_ranking_rows(
    rows: Sequence[Mapping[str, Any]],
    *,
    items_field: str,
    rank_field: str,
) -> dict[str, tuple[str, ...]]:
    """Normalize BM25 or Hard/Soft rows using explicit field names."""
    _require_id(items_field, "items_field")
    _require_id(rank_field, "rank_field")
    result: dict[str, tuple[str, ...]] = {}
    for row_number, row in enumerate(rows, 1):
        query_id = _require_id(row.get("query_id"), f"ranking row {row_number}.query_id")
        if query_id in result:
            raise RQ2ValidationError(f"duplicate ranking query_id: {query_id}")
        items = row.get(items_field)
        if not isinstance(items, list):
            raise RQ2ValidationError(f"{query_id}.{items_field} must be a list")
        chunk_ids: list[str] = []
        ranks: list[int] = []
        for position, item in enumerate(items, 1):
            if not isinstance(item, Mapping):
                raise RQ2ValidationError(f"{query_id}.{items_field}[{position}] is invalid")
            chunk_ids.append(
                _require_id(item.get("chunk_id"), f"{query_id}.{items_field}[{position}].chunk_id")
            )
            rank = item.get(rank_field)
            if type(rank) is not int or rank <= 0:
                raise RQ2ValidationError(
                    f"{query_id}.{items_field}[{position}].{rank_field} is invalid: {rank!r}"
                )
            ranks.append(rank)
        validate_ranking_ids(chunk_ids, label=f"{query_id}.{items_field}")
        if ranks != list(range(1, len(ranks) + 1)):
            raise RQ2ValidationError(
                f"{query_id}.{items_field} ranks must be ordered and consecutive from one"
            )
        result[query_id] = tuple(chunk_ids)
    return result


def normalize_source_eligibility_rows(
    rows: Sequence[Mapping[str, Any]],
    *,
    allowed_chunk_ids_by_query: Mapping[str, Iterable[str]] | None = None,
) -> dict[tuple[str, str], tuple[dict[str, Any], ...]]:
    """Validate method-independent, human-adjudicated reconstruction conditions."""
    grouped: dict[tuple[str, str], list[dict[str, Any]]] = {}
    source_set_ids: set[str] = set()
    for row_number, row in enumerate(rows, 1):
        if not isinstance(row, Mapping):
            raise RQ2ValidationError(f"source eligibility row {row_number} must be an object")
        query_id = _require_id(row.get("query_id"), f"source row {row_number}.query_id")
        unit_id = _require_id(row.get("unit_id"), f"source row {row_number}.unit_id")
        source_set_id = _require_id(
            row.get("source_set_id"), f"source row {row_number}.source_set_id"
        )
        if source_set_id in source_set_ids:
            raise RQ2ValidationError(f"duplicate source_set_id: {source_set_id}")
        source_set_ids.add(source_set_id)
        if row.get("source_verified") is not True or row.get("source_eligible") is not True:
            raise RQ2ValidationError(f"{source_set_id} must be verified and eligible")
        if row.get("adjudication_status") != "HUMAN_CONFIRMED":
            raise RQ2ValidationError(f"{source_set_id} is not HUMAN_CONFIRMED")
        if row.get("eligibility_type") != "TEMPORAL_RECONSTRUCTION":
            raise RQ2ValidationError(f"{source_set_id} has unsupported eligibility_type")
        allowed = None
        if allowed_chunk_ids_by_query is not None:
            if query_id not in allowed_chunk_ids_by_query:
                raise RQ2ValidationError(f"{source_set_id} refers to an unknown query")
            allowed = allowed_chunk_ids_by_query[query_id]
        chunks = validate_ranking_ids(
            row.get("chunk_ids"),
            allowed_chunk_ids=allowed,
            label=f"{source_set_id}.chunk_ids",
        )
        if not chunks:
            raise RQ2ValidationError(f"{source_set_id}.chunk_ids must not be empty")
        conditions = row.get("conditions")
        if not isinstance(conditions, list) or not conditions:
            raise RQ2ValidationError(f"{source_set_id}.conditions must be non-empty")
        condition_chunks: set[str] = set()
        for condition_index, condition in enumerate(conditions, 1):
            if not isinstance(condition, Mapping):
                raise RQ2ValidationError(
                    f"{source_set_id}.conditions[{condition_index}] must be an object"
                )
            if condition.get("condition_type") != "VALUE_PERIOD_MAPPING":
                raise RQ2ValidationError(f"{source_set_id} has an unsupported condition")
            chunk_id = _require_id(
                condition.get("chunk_id"),
                f"{source_set_id}.conditions[{condition_index}].chunk_id",
            )
            if chunk_id not in chunks or chunk_id in condition_chunks:
                raise RQ2ValidationError(f"{source_set_id} has invalid condition coverage")
            condition_chunks.add(chunk_id)
            claims = condition.get("required_value_claims")
            if not isinstance(claims, list) or not claims:
                raise RQ2ValidationError(f"{source_set_id} has no required value claims")
            claim_indexes: set[int] = set()
            for claim_index, claim in enumerate(claims, 1):
                normalized_claim = _normalize_value_mapping(
                    claim, f"{source_set_id}.claims[{claim_index}]"
                )
                value_index = normalized_claim["value_index"]
                if value_index in claim_indexes:
                    raise RQ2ValidationError(
                        f"{source_set_id} repeats value_index {value_index}"
                    )
                claim_indexes.add(value_index)
        audit = row.get("source_mapping_audit", [])
        if not isinstance(audit, list):
            raise RQ2ValidationError(f"{source_set_id}.source_mapping_audit must be a list")
        _validate_effective_mappings(audit, f"{source_set_id}.source_mapping_audit")
        grouped.setdefault((query_id, unit_id), []).append(dict(row))
    return {key: tuple(value) for key, value in grouped.items()}


def normalize_candidate_value_rows(
    rows: Sequence[Mapping[str, Any]],
) -> dict[str, tuple[str, ...]]:
    """Normalize candidate values from either flat rows or query/candidates rows."""
    flattened: list[Mapping[str, Any]] = []
    for row in rows:
        candidates = row.get("candidates") if isinstance(row, Mapping) else None
        if isinstance(candidates, list):
            flattened.extend(candidates)
        else:
            flattened.append(row)
    result: dict[str, tuple[str, ...]] = {}
    for row_number, row in enumerate(flattened, 1):
        chunk_id = _require_id(row.get("chunk_id"), f"candidate row {row_number}.chunk_id")
        context = row.get("context")
        values = context.get("values") if isinstance(context, Mapping) else None
        if not isinstance(values, list):
            raise RQ2ValidationError(f"{chunk_id}.context.values must be a list")
        raw_values: list[str] = []
        for value_index, value in enumerate(values):
            if not isinstance(value, Mapping):
                raise RQ2ValidationError(f"{chunk_id}.values[{value_index}] must be an object")
            raw_values.append(
                _require_id(value.get("raw_value"), f"{chunk_id}.values[{value_index}].raw_value")
            )
        existing = result.get(chunk_id)
        current = tuple(raw_values)
        if existing is not None and existing != current:
            raise RQ2ValidationError(f"conflicting candidate values for {chunk_id}")
        result[chunk_id] = current
    return result


def normalize_method_effective_period_rows(
    rows: Sequence[Mapping[str, Any]],
    candidate_values_by_chunk: Mapping[str, Sequence[str]],
    *,
    accepted_decisions: Iterable[str] = ("KEEP_VERIFIED", "RECONCILE"),
) -> dict[str, tuple[dict[str, Any], ...]]:
    """Join ordered method periods to frozen values; abstentions emit no mapping."""
    accepted = set(accepted_decisions)
    result: dict[str, tuple[dict[str, Any], ...]] = {}
    for row_number, row in enumerate(rows, 1):
        chunk_id = _require_id(row.get("chunk_id"), f"method row {row_number}.chunk_id")
        if chunk_id in result:
            raise RQ2ValidationError(f"duplicate method output for {chunk_id}")
        if chunk_id not in candidate_values_by_chunk:
            raise RQ2ValidationError(f"method output has unknown chunk {chunk_id}")
        if row.get("decision") not in accepted:
            result[chunk_id] = ()
            continue
        periods = row.get("effective_periods")
        values = tuple(candidate_values_by_chunk[chunk_id])
        if not isinstance(periods, list) or len(periods) != len(values):
            raise RQ2ValidationError(
                f"{chunk_id}.effective_periods must align one-to-one with candidate values"
            )
        mappings = tuple(
            {
                "value_index": value_index,
                "raw_value": raw_value,
                "period": period,
            }
            for value_index, (raw_value, period) in enumerate(zip(values, periods))
        )
        _validate_effective_mappings(mappings, f"{chunk_id}.effective_mappings")
        result[chunk_id] = mappings
    return result


