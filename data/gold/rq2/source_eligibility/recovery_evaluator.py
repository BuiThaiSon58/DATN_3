"""Fail-closed evaluator contract for method-neutral RQ2 recovery plans."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

DIMENSIONS = {
    "CLAIM_IDENTITY", "NUMERIC_VALUE", "UNIT_SCALE", "TEMPORAL_ALIGNMENT",
    "CONTEXT_HIERARCHY", "SOURCE_SCOPE", "CONTENT_COMPLETENESS", "SOURCE_TRACEABILITY",
}
OBSERVATION_STATES = {
    "PRESENT", "MISSING", "INCORRECT", "AMBIGUOUS", "NOT_ASSESSED",
    "NOT_APPLICABLE",
}
ADJUDICATION_REVIEW_STATUSES = {"MIGRATED_UNREVIEWED", "HUMAN_ADJUDICATED"}
TEMPORAL_ONLY_STATUSES = {
    "SUFFICIENT_IF_TEMPORAL_CORRECT",
    "INSUFFICIENT_AFTER_TEMPORAL",
    "NOT_ASSESSED",
}
NON_REALIZED_STATUSES = {
    "NOT_RECOVERABLE_UNDER_REGISTERED_OPERATIONS",
    "RECOVERY_PATH_NOT_ASSESSED",
    "RECOVERY_PATH_NOT_YET_CONFIRMED",
}


class RecoveryEvaluationError(ValueError):
    pass


def _validate_temporal_only_assessment(assessment: Any, blind_id: Any) -> None:
    if not isinstance(assessment, Mapping):
        raise RecoveryEvaluationError(f"missing temporal-only assessment: {blind_id}")
    status = assessment.get("status")
    if status not in TEMPORAL_ONLY_STATUSES:
        raise RecoveryEvaluationError(f"invalid temporal-only status: {blind_id}")
    assessed = assessment.get("assessed_dimensions")
    remaining = assessment.get("remaining_blocking_dimensions")
    if not isinstance(assessed, list) or len(assessed) != len(set(assessed)):
        raise RecoveryEvaluationError(f"invalid assessed dimensions: {blind_id}")
    if not isinstance(remaining, list) or len(remaining) != len(set(remaining)):
        raise RecoveryEvaluationError(f"invalid remaining blockers: {blind_id}")
    allowed = DIMENSIONS - {"TEMPORAL_ALIGNMENT"}
    if not set(assessed).issubset(allowed) or not set(remaining).issubset(allowed):
        raise RecoveryEvaluationError(f"invalid temporal-only dimension: {blind_id}")
    if status == "NOT_ASSESSED":
        if assessed or remaining or assessment.get("review_basis") is not None:
            raise RecoveryEvaluationError(f"NOT_ASSESSED must remain blank: {blind_id}")
        return
    if not isinstance(assessment.get("review_basis"), str) or not assessment["review_basis"].strip():
        raise RecoveryEvaluationError(f"reviewed temporal assessment requires basis: {blind_id}")
    if not assessed:
        raise RecoveryEvaluationError(f"reviewed temporal assessment requires dimensions: {blind_id}")
    if status == "SUFFICIENT_IF_TEMPORAL_CORRECT" and remaining:
        raise RecoveryEvaluationError(f"sufficient temporal assessment retains blockers: {blind_id}")
    if status == "INSUFFICIENT_AFTER_TEMPORAL" and not remaining:
        raise RecoveryEvaluationError(f"insufficient temporal assessment lacks blockers: {blind_id}")


def _period_key(period: Mapping[str, Any]) -> tuple[str, ...]:
    kind = str(period.get("type", "")).upper()
    if kind in {"RANGE", "YEAR"}:
        return kind, str(period.get("start", "")), str(period.get("end", ""))
    if kind in {"POINT", "POINT_IN_TIME"}:
        return "POINT", str(period.get("date") or period.get("end") or period.get("start") or "")
    raise RecoveryEvaluationError(f"unsupported period: {period!r}")


def validate_recovery_records(records: Sequence[Mapping[str, Any]]) -> dict[str, int]:
    if len(records) != 146:
        raise RecoveryEvaluationError("expected 146 PARTIAL recovery records")
    blind_ids = [row.get("blind_id") for row in records]
    if len(set(blind_ids)) != 146:
        raise RecoveryEvaluationError("blind_id must be unique")
    confirmed_hypotheses = 0
    confirmed_plans = 0
    for row in records:
        observations = row.get("observations", [])
        observed = {item.get("dimension") for item in observations}
        if observed != DIMENSIONS or len(observations) != len(DIMENSIONS):
            raise RecoveryEvaluationError(f"incomplete observations: {row.get('blind_id')}")
        invalid_states = sorted(
            {item.get("state") for item in observations} - OBSERVATION_STATES
        )
        if invalid_states:
            raise RecoveryEvaluationError(
                f"invalid observation states for {row.get('blind_id')}: {invalid_states}"
            )
        review_status = row.get("provenance", {}).get("adjudication_review_status")
        if review_status not in ADJUDICATION_REVIEW_STATUSES:
            raise RecoveryEvaluationError(
                f"invalid adjudication_review_status for {row.get('blind_id')}: "
                f"{review_status!r}"
            )
        hypotheses = {item.get("hypothesis_id"): item for item in row.get("recovery_hypotheses", [])}
        if None in hypotheses or len(hypotheses) != len(row.get("recovery_hypotheses", [])):
            raise RecoveryEvaluationError(f"invalid hypothesis identity: {row.get('blind_id')}")
        confirmed_hypotheses += sum(item.get("status") == "CONFIRMED" for item in hypotheses.values())
        plan = row.get("potential_sufficiency", {})
        status = plan.get("status")
        required = plan.get("required_hypothesis_ids", [])
        if status == "RECOVERABLE_IF_ALL_CONDITIONS_MET":
            confirmed_plans += 1
            if not required:
                raise RecoveryEvaluationError("confirmed plan requires hypotheses")
            for hid in required:
                if hid not in hypotheses or hypotheses[hid].get("status") != "CONFIRMED":
                    raise RecoveryEvaluationError(f"unconfirmed required hypothesis: {hid}")
                if not hypotheses[hid].get("conditions"):
                    raise RecoveryEvaluationError(f"conditionless confirmed hypothesis: {hid}")
            temporal_required = any(
                "TEMPORAL_ALIGNMENT" in hypotheses[hid].get("target_dimensions", [])
                for hid in required
            )
            if temporal_required:
                _validate_temporal_only_assessment(
                    plan.get("temporal_only_assessment"), row.get("blind_id")
                )
        elif status in NON_REALIZED_STATUSES:
            if status == "NOT_RECOVERABLE_UNDER_REGISTERED_OPERATIONS" and required:
                raise RecoveryEvaluationError("not-recoverable plan cannot require hypotheses")
        else:
            raise RecoveryEvaluationError(f"unsupported potential status: {status!r}")
    return {
        "record_count": len(records),
        "confirmed_hypothesis_count": confirmed_hypotheses,
        "confirmed_plan_count": confirmed_plans,
    }


def _mapping_condition_met(condition: Mapping[str, Any], chunk_id: str,
                           outputs: Mapping[str, Any]) -> bool:
    mappings = outputs.get("value_period_mappings_by_chunk", {}).get(chunk_id, [])
    expected_period = condition.get("source_period") or condition.get("period")
    for item in mappings:
        actual_period = item.get("source_period") or item.get("period")
        if (
            item.get("value_index") == condition.get("value_index")
            and item.get("raw_value") == condition.get("raw_value")
            and isinstance(actual_period, Mapping)
            and isinstance(expected_period, Mapping)
            and _period_key(actual_period) == _period_key(expected_period)
        ):
            return True
    return False


def _rule_condition_met(condition: Mapping[str, Any], chunks: set[str],
                        outputs: Mapping[str, Any]) -> bool:
    for item in outputs.get("rule_applications", []):
        if (
            item.get("status") == "SUCCESS"
            and item.get("application_id") == condition.get("application_id")
            and item.get("rule_id") == condition.get("rule_id")
            and item.get("rule_version") == condition.get("rule_version")
            and set(item.get("chunk_ids", [])) == chunks
        ):
            return True
    return False


def _normalization_condition_met(chunk_id: str, outputs: Mapping[str, Any]) -> bool:
    return any(
        item.get("status") == "SUCCESS"
        and item.get("normalization_type") == "DIGIT_PRESERVING_NORMALIZATION"
        for item in outputs.get("normalizations_by_chunk", {}).get(chunk_id, [])
    )


def is_recovery_plan_realized(record: Mapping[str, Any], top_k_ids: Sequence[str],
                              method_outputs: Mapping[str, Any]) -> bool:
    """Credit only actual outputs satisfying every condition of a confirmed plan."""
    plan = record.get("potential_sufficiency", {})
    if plan.get("status") != "RECOVERABLE_IF_ALL_CONDITIONS_MET":
        return False
    chunks = set(plan.get("chunk_ids", []))
    if not chunks or not chunks.issubset(set(top_k_ids)):
        return False
    hypotheses = {item["hypothesis_id"]: item for item in record.get("recovery_hypotheses", [])}
    required_ids = plan.get("required_hypothesis_ids", [])
    if any(
        "TEMPORAL_ALIGNMENT" in hypotheses.get(hid, {}).get("target_dimensions", [])
        for hid in required_ids
    ):
        assessment = plan.get("temporal_only_assessment", {})
        if assessment.get("status") != "SUFFICIENT_IF_TEMPORAL_CORRECT":
            return False
        if assessment.get("remaining_blocking_dimensions"):
            return False
    for hid in required_ids:
        hypothesis = hypotheses.get(hid)
        if not hypothesis or hypothesis.get("status") != "CONFIRMED":
            return False
        for condition in hypothesis.get("conditions", []):
            kind = condition.get("condition_type")
            chunk_id = record.get("chunk_id")
            if kind == "VALUE_PERIOD_MAPPING":
                if not _mapping_condition_met(condition, chunk_id, method_outputs):
                    return False
            elif kind == "REGISTERED_RULE_APPLICATION":
                if not _rule_condition_met(condition, chunks, method_outputs):
                    return False
            elif kind == "DIGIT_PRESERVING_NORMALIZATION":
                if not _normalization_condition_met(chunk_id, method_outputs):
                    return False
            else:
                raise RecoveryEvaluationError(f"unsupported condition type: {kind!r}")
    return True

