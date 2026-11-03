"""Build method-neutral RQ2 recovery annotation V2.1.

Gold-side inputs only: no ranking, SG-STR prediction or method outcome is read.
"""

from __future__ import annotations

import hashlib
import json
from collections import Counter
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
WORKLIST = HERE / "blind_source_worklist.jsonl"
LEGACY_AUDIT = HERE / "temporal_source_adjudication.jsonl"
TEMPORAL_ONLY_ADJUDICATION = HERE / "temporal_only_adjudication.jsonl"
UNIT_SUPPORT = ROOT / "data/gold/rq2/support_annotation/unit_support_draft.jsonl"
INFERENCE_AUDIT = ROOT / "data/gold/rq2/support_annotation/inference_audit.json"
RULES = ROOT / "data/gold/rq2/rules/inference_rules.json"
POOL = ROOT / "data/output/rq1/shared/v2/query_candidates_v2.jsonl"
LOCK = ROOT / "data/output/rq1/shared/v2/query_candidates_v2.lock.json"
OUT = HERE / "recovery_eligibility_annotation.jsonl"
MANIFEST = HERE / "recovery_eligibility_manifest.json"
REPORT = HERE / "SOURCE_ELIGIBILITY_FINAL.md"

EXPECTED_POOL = "0560bb6ff6efc7e7a1c4450e49284a9d93cb1fc9c1f14d1d7fe541ad2351f678"
EXPECTED_LOCK = "68e4731663c4bb80f0c582a9312914ec70ee489f5f114991b734daafd4714d2a"
DIMENSIONS = (
    "CLAIM_IDENTITY", "NUMERIC_VALUE", "UNIT_SCALE", "TEMPORAL_ALIGNMENT",
    "CONTEXT_HIERARCHY", "SOURCE_SCOPE", "CONTENT_COMPLETENESS", "SOURCE_TRACEABILITY",
)
OBSERVATION_STATES = {
    "PRESENT", "MISSING", "INCORRECT", "AMBIGUOUS", "NOT_ASSESSED",
    "NOT_APPLICABLE",
}
TEMPORAL_ONLY_STATUSES = {
    "SUFFICIENT_IF_TEMPORAL_CORRECT",
    "INSUFFICIENT_AFTER_TEMPORAL",
    "NOT_ASSESSED",
}
UNIT_SENSITIVE_KEYS = {
    ("Q039", "U1", "C14"), ("Q069", "U1", "C17"),
    ("Q069", "U2", "C17"), ("Q079", "U1", "C04"),
    ("Q080", "U1", "C28"), ("Q080", "U2", "C28"),
}
DERIVATION_KEYS = {
    ("Q017", "U1", "C21"): ("SUM_COMPONENTS_TO_UNIT_TOTAL", "1.1"),
    ("Q026", "U1", "C27"): ("BALANCE_SHEET_TOTAL_ASSETS_FROM_TOTAL_RESOURCES", "1.0"),
    ("Q026", "U2", "C27"): ("BALANCE_SHEET_TOTAL_ASSETS_FROM_TOTAL_RESOURCES", "1.0"),
}


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def repair_text(value: str) -> str:
    result = value
    for _ in range(2):
        if not any(marker in result for marker in ("Ã", "Ä", "á»", "â")):
            break
        candidates = []
        for encoding in ("cp1252", "latin-1"):
            try:
                candidates.append(result.encode(encoding).decode("utf-8"))
            except (UnicodeEncodeError, UnicodeDecodeError):
                pass
        if not candidates:
            break
        candidate = min(candidates, key=lambda text: sum(text.count(marker) for marker in ("Ã", "Ä", "á»", "â")))
        if candidate == result:
            break
        result = candidate
    return result


def has(text: str, *phrases: str) -> bool:
    return any(phrase in text for phrase in phrases)


def obs(dimension: str, state: str, basis: str) -> dict[str, str]:
    return {"dimension": dimension, "state": state, "basis": basis}


def hyp(hid: str, family: str, dimensions: list[str], status: str,
        conditions: list[dict[str, Any]], basis: str) -> dict[str, Any]:
    return {
        "hypothesis_id": hid, "operation_family": family,
        "target_dimensions": dimensions, "status": status,
        "conditions": conditions, "basis": basis,
    }


def validate_temporal_only_decision(
    decision: dict[str, Any], source_row: dict[str, Any]
) -> None:
    identity_fields = ("blind_id", "query_id", "unit_id", "display_id", "chunk_id")
    if any(decision.get(field) != source_row.get(field) for field in identity_fields):
        raise ValueError(f"temporal-only identity mismatch: {source_row['blind_id']}")
    assessment = decision.get("temporal_only_assessment")
    if not isinstance(assessment, dict):
        raise ValueError(f"missing temporal-only assessment: {source_row['blind_id']}")
    status = assessment.get("status")
    if status not in TEMPORAL_ONLY_STATUSES:
        raise ValueError(f"invalid temporal-only status: {source_row['blind_id']}")
    assessed = assessment.get("assessed_dimensions")
    remaining = assessment.get("remaining_blocking_dimensions")
    if not isinstance(assessed, list) or len(assessed) != len(set(assessed)):
        raise ValueError(f"invalid assessed_dimensions: {source_row['blind_id']}")
    if not isinstance(remaining, list) or len(remaining) != len(set(remaining)):
        raise ValueError(f"invalid remaining_blocking_dimensions: {source_row['blind_id']}")
    allowed_non_temporal = set(DIMENSIONS) - {"TEMPORAL_ALIGNMENT"}
    if not set(assessed).issubset(allowed_non_temporal):
        raise ValueError(f"invalid assessed dimension: {source_row['blind_id']}")
    if not set(remaining).issubset(allowed_non_temporal):
        raise ValueError(f"invalid remaining blocker: {source_row['blind_id']}")
    updates = decision.get("observation_updates")
    if not isinstance(updates, list):
        raise ValueError(f"observation_updates must be a list: {source_row['blind_id']}")
    update_dimensions: set[str] = set()
    for update in updates:
        if not isinstance(update, dict):
            raise ValueError(f"invalid observation update: {source_row['blind_id']}")
        dimension = update.get("dimension")
        if dimension not in allowed_non_temporal or dimension in update_dimensions:
            raise ValueError(f"invalid/duplicate observation update: {source_row['blind_id']}")
        if update.get("state") not in OBSERVATION_STATES:
            raise ValueError(f"invalid observation update state: {source_row['blind_id']}")
        if not isinstance(update.get("basis"), str) or not update["basis"].strip():
            raise ValueError(f"observation update requires basis: {source_row['blind_id']}")
        update_dimensions.add(dimension)
    if status == "NOT_ASSESSED":
        if assessed or remaining or assessment.get("review_basis") is not None or updates:
            raise ValueError(f"NOT_ASSESSED must remain blank: {source_row['blind_id']}")
        return
    if not isinstance(assessment.get("review_basis"), str) or not assessment["review_basis"].strip():
        raise ValueError(f"reviewed temporal assessment requires basis: {source_row['blind_id']}")
    if not assessed:
        raise ValueError(f"reviewed temporal assessment requires assessed dimensions: {source_row['blind_id']}")
    if status == "SUFFICIENT_IF_TEMPORAL_CORRECT" and remaining:
        raise ValueError(f"sufficient temporal assessment cannot retain blockers: {source_row['blind_id']}")
    if status == "INSUFFICIENT_AFTER_TEMPORAL" and not remaining:
        raise ValueError(f"insufficient temporal assessment requires blockers: {source_row['blind_id']}")


def structure_reason(row: dict[str, Any]) -> tuple[list[dict[str, str]], str, bool]:
    """Convert an existing human reason to dimensions; never infer success."""
    reason = repair_text(row["representation_reason"]).lower()
    candidate = row["candidate"]
    context = candidate.get("context") or {}
    states = {dimension: ["NOT_ASSESSED", "LEGACY_HUMAN_REASON_STRUCTURED_V2"] for dimension in DIMENSIONS}
    if candidate.get("source_file") and (candidate.get("source_location") or {}).get("page") is not None:
        states["SOURCE_TRACEABILITY"] = ["PRESENT", "FROZEN_CANDIDATE_SOURCE_POINTER"]
    if has(reason, "đúng ", "cùng báo cáo", "cùng trang", "đúng nguồn"):
        states["SOURCE_SCOPE"] = ["PRESENT", "LEGACY_HUMAN_REASON"]

    temporal = has(
        reason, "thiếu header", "không có header", "không giữ header", "thiếu ngày",
        "thứ tự cột", "liên kết cột", "ghép thứ tự cột", "khoảng thời gian",
        "thiếu định danh kỳ", "không xác định rõ", "cần ghép",
    )
    if temporal:
        states["TEMPORAL_ALIGNMENT"] = ["MISSING", "LEGACY_HUMAN_REASON"]

    context_missing = has(
        reason, "thiếu heading", "thiếu tiêu đề", "thiếu chủ ngữ", "parent header",
        "tiểu mục", "cắt trước", "cắt sau", "phần đoạn trích", "ngữ cảnh",
        "không trực tiếp liệt kê", "không trực tiếp xác nhận", "vai trò",
    )
    if context_missing:
        states["CONTEXT_HIERARCHY"] = ["MISSING", "LEGACY_HUMAN_REASON"]

    if has(reason, "ocr ghi sai", "lỗi dấu", "sai thành", "nhầm thành", "xấp xỉ", "làm tròn", "khoảng "):
        states["NUMERIC_VALUE"] = ["INCORRECT", "LEGACY_HUMAN_REASON"]
    elif context.get("values"):
        states["NUMERIC_VALUE"] = ["PRESENT", "FROZEN_CANDIDATE_STRUCTURED_VALUE"]

    missing_value = has(
        reason, "missing_target_detail", "không có số vnd", "thiếu giá trị mục tiêu",
        "thiếu giá trị vnd", "không chứa giá trị", "không cung cấp giá trị",
        "không có giá trị", "chưa đến dòng", "thiếu số cuối kỳ", "không có số cuối kỳ",
        "không chứa tổng", "không nêu chính xác", "thiếu toàn bộ thành phần",
    )
    if missing_value:
        states["NUMERIC_VALUE"] = ["MISSING", "LEGACY_HUMAN_REASON"]

    if has(reason, "không có số vnd", "thiếu giá trị vnd", "thiếu đơn vị", "không giữ đơn vị"):
        states["UNIT_SCALE"] = ["MISSING", "LEGACY_HUMAN_REASON"]
    elif context.get("unit") or context.get("raw_unit") or context.get("normalized_unit"):
        states["UNIT_SCALE"] = ["PRESENT", "FROZEN_CANDIDATE_UNIT_METADATA"]

    wrong_claim = has(
        reason, "không phải tổng", "không phải mã", "không phải lời", "không phải tiền",
        "chỉ là cấu phần", "chỉ là thành phần", "khác bản chất", "khác mã",
        "không trực tiếp cho tổng", "không phải direct_support", "sai chỉ tiêu",
    )
    if wrong_claim:
        states["CLAIM_IDENTITY"] = ["INCORRECT", "LEGACY_HUMAN_REASON"]
    elif has(reason, "đúng chỉ tiêu", "xác định chỉ tiêu", "dòng ", "mã "):
        states["CLAIM_IDENTITY"] = ["PRESENT", "LEGACY_HUMAN_REASON"]

    if has(reason, "thiếu", "không chứa", "không nêu", "không trực tiếp", "chưa đủ", "không đủ", "cắt trước", "cắt sau", "chưa đến dòng"):
        states["CONTENT_COMPLETENESS"] = ["MISSING", "LEGACY_HUMAN_REASON"]

    # A narrative assertion does not require a numeric value or unit scale to
    # satisfy the annotated evidence unit. NOT_APPLICABLE is distinct from
    # NOT_ASSESSED: these dimensions were considered and are outside the unit
    # evidence contract.
    if row.get("required_unit", {}).get("unit_type") == "NARRATIVE_ASSERTION":
        states["NUMERIC_VALUE"] = [
            "NOT_APPLICABLE", "REQUIRED_UNIT_TYPE_NARRATIVE_ASSERTION"
        ]
        states["UNIT_SCALE"] = [
            "NOT_APPLICABLE", "REQUIRED_UNIT_TYPE_NARRATIVE_ASSERTION"
        ]

    hard_negative = wrong_claim or missing_value
    attribute_deficit = any(states[d][0] in {"MISSING", "INCORRECT", "AMBIGUOUS"}
                            for d in ("TEMPORAL_ALIGNMENT", "UNIT_SCALE", "CONTEXT_HIERARCHY"))
    priority = (
        "LOW_REGISTERED_OPERATION_FIT" if hard_negative else
        "HIGH_SOURCE_ATTRIBUTE_REVIEW" if attribute_deficit else
        "STANDARD_OPERATION_REVIEW"
    )
    return [obs(dimension, *states[dimension]) for dimension in DIMENSIONS], priority, hard_negative


def approved_groups(unit: dict[str, Any] | None, chunk_id: str) -> list[list[str]]:
    if not unit or unit.get("human_support_sets") is None:
        return []
    groups = [list(group) for group in unit.get("human_support_sets", []) if chunk_id in group]
    return sorted(groups, key=lambda group: (len(group), group))


def main() -> None:
    pool_pre, lock_pre = sha256(POOL), sha256(LOCK)
    if pool_pre != EXPECTED_POOL or lock_pre != EXPECTED_LOCK:
        raise ValueError("frozen pool or lock hash differs before build")

    worklist = read_jsonl(WORKLIST)
    legacy = {row["blind_id"]: row for row in read_jsonl(LEGACY_AUDIT)}
    temporal_only = {
        row["blind_id"]: row for row in read_jsonl(TEMPORAL_ONLY_ADJUDICATION)
    }
    units = {(row["query_id"], row["unit_id"]): row for row in read_jsonl(UNIT_SUPPORT)}
    audits = {(row["query_id"], row["unit_id"]): row for row in json.loads(INFERENCE_AUDIT.read_text(encoding="utf-8"))}
    rules = {(row["rule_id"], row["rule_version"])
             for row in json.loads(RULES.read_text(encoding="utf-8"))["rules"]}
    if len(worklist) != 146 or len(legacy) != 146:
        raise ValueError("expected complete 146-record PARTIAL worklist")
    temporal_positive_ids = {
        blind_id for blind_id, row in legacy.items()
        if row.get("decision") == "ELIGIBLE_UNIQUE_TEMPORAL_MAPPING"
    }
    if len(temporal_only) != 13 or set(temporal_only) != temporal_positive_ids:
        raise ValueError("temporal-only adjudication must cover exactly 13 temporal-positive blind_ids")

    records: list[dict[str, Any]] = []
    for row in worklist:
        old = legacy[row["blind_id"]]
        key = (row["query_id"], row["unit_id"], row["display_id"])
        unit = units.get((row["query_id"], row["unit_id"]))
        groups = approved_groups(unit, row["chunk_id"])
        observations, priority, hard_negative = structure_reason(row)
        record: dict[str, Any] = {
            "schema_version": "RQ2_RECOVERY_ANNOTATION_V2.1",
            "blind_id": row["blind_id"], "query_id": row["query_id"],
            "unit_id": row["unit_id"], "display_id": row["display_id"], "chunk_id": row["chunk_id"],
            "representation": {"label": "PARTIAL", "basis": "FROZEN_CANDIDATE_REPRESENTATION", "legacy_reason": row["representation_reason"]},
            "observations": observations,
            "recovery_hypotheses": [],
            "potential_sufficiency": {"status": "RECOVERY_PATH_NOT_ASSESSED", "chunk_ids": [row["chunk_id"]], "required_hypothesis_ids": []},
            "representation_support_context": {
                "member_of_approved_unit_support_sets": bool(groups),
                "approved_unit_support_sets": groups,
                "note": "Unit-level representation support is evaluated separately and is not credited as pair recovery.",
            },
            "annotation_status": "STRUCTURED_OBSERVATIONS_ONLY",
            "review_priority": priority,
            "provenance": {
                "method_outputs_used": False,
                "annotator_count": 1,
                "migration_basis": "LEGACY_GOLD_SIDE_ANNOTATION",
                "adjudication_review_status": "MIGRATED_UNREVIEWED",
            },
        }

        if old["decision"] == "ELIGIBLE_UNIQUE_TEMPORAL_MAPPING":
            temporal_decision = temporal_only[row["blind_id"]]
            validate_temporal_only_decision(temporal_decision, row)
            hid = f"{row['blind_id']}:SOURCE_ATTRIBUTE_RECOVERY:TEMPORAL_ALIGNMENT"
            by_dim = {item["dimension"]: item for item in record["observations"]}
            by_dim["TEMPORAL_ALIGNMENT"] = obs("TEMPORAL_ALIGNMENT", "MISSING", "SOURCE_VERIFIED_LEGACY_V1")
            for update in temporal_decision["observation_updates"]:
                by_dim[update["dimension"]] = obs(
                    update["dimension"], update["state"], update["basis"]
                )
            record["observations"] = [by_dim[d] for d in DIMENSIONS]
            record["recovery_hypotheses"] = [hyp(
                hid, "SOURCE_ATTRIBUTE_RECOVERY", ["TEMPORAL_ALIGNMENT"], "CONFIRMED",
                [{"condition_type": "VALUE_PERIOD_MAPPING", **item} for item in old["source_derived_value_period_mapping"]],
                "PDF_VERIFIED_LEGACY_V1",
            )]
            record["potential_sufficiency"] = {
                "status": "RECOVERABLE_IF_ALL_CONDITIONS_MET",
                "scope": "SINGLE_CHUNK_RECOVERY",
                "chunk_ids": [row["chunk_id"]],
                "required_hypothesis_ids": [hid],
                "temporal_only_assessment": temporal_decision["temporal_only_assessment"],
            }
            record["annotation_status"], record["review_priority"] = "STRUCTURED_CONFIRMED", "CONFIRMED_PLAN"
            record["provenance"]["adjudication_review_status"] = "HUMAN_ADJUDICATED"

        elif key in UNIT_SENSITIVE_KEYS:
            dimensions = ["TEMPORAL_ALIGNMENT", "UNIT_SCALE"] + (["CLAIM_IDENTITY"] if key == ("Q079", "U1", "C04") else [])
            by_dim = {item["dimension"]: item for item in record["observations"]}
            hypotheses = []
            for dimension in dimensions:
                state = "INCORRECT" if dimension == "CLAIM_IDENTITY" else "MISSING"
                by_dim[dimension] = obs(dimension, state, "AUDITED_2026_10_28")
                family = "REPRESENTATION_NORMALIZATION" if dimension == "CLAIM_IDENTITY" else "SOURCE_ATTRIBUTE_RECOVERY"
                hypotheses.append(hyp(
                    f"{row['blind_id']}:{family}:{dimension}", family, [dimension], "NOT_ASSESSED", [],
                    "REQUIRES_OPERATION_SPECIFIC_SOURCE_CONDITIONS",
                ))
            record["observations"] = [by_dim[d] for d in DIMENSIONS]
            record["recovery_hypotheses"] = hypotheses
            record["potential_sufficiency"] = {"status": "RECOVERY_PATH_NOT_YET_CONFIRMED", "chunk_ids": [row["chunk_id"]], "required_hypothesis_ids": [h["hypothesis_id"] for h in hypotheses]}
            record["annotation_status"], record["review_priority"] = "STRUCTURED_DEFICITS_ONLY", "HIGH_MULTI_DIMENSION_REVIEW"

        elif key in DERIVATION_KEYS:
            rule_id, version = DERIVATION_KEYS[key]
            audit = audits.get((row["query_id"], row["unit_id"]))
            if (rule_id, version) not in rules or audit is None or unit is None:
                raise ValueError(f"missing registered derivation linkage: {key}")
            if [row["chunk_id"]] not in unit.get("human_support_sets", []):
                raise ValueError(f"missing human support selection: {key}")
            if audit.get("application_approval_status") != "HUMAN_APPROVED" or audit.get("included_in_human_support_sets") is not True:
                raise ValueError(f"application not explicitly approved: {key}")
            if key == ("Q017", "U1", "C21") and audit.get("conflict", {}).get("operands_independently_verified") is not True:
                raise ValueError("Q017 operands remain unverified")
            target = "NUMERIC_VALUE" if row["query_id"] == "Q017" else "CLAIM_IDENTITY"
            by_dim = {item["dimension"]: item for item in record["observations"]}
            by_dim[target] = obs(target, "INCORRECT" if row["query_id"] == "Q017" else "MISSING", "HUMAN_ADJUDICATED_UNIT_SUPPORT")
            record["observations"] = [by_dim[d] for d in DIMENSIONS]
            record["recovery_hypotheses"] = [hyp(
                f"{row['blind_id']}:RULE_BASED_DERIVATION:{target}", "RULE_BASED_DERIVATION", [target], "CONFIRMED",
                [{"condition_type": "REGISTERED_RULE_APPLICATION", "rule_id": rule_id, "rule_version": version, "application_id": audit["application_id"]}],
                "REGISTERED_RULE_AND_EXPLICIT_HUMAN_APPLICATION_APPROVAL",
            )]
            if key == ("Q026", "U2", "C27"):
                by_dim = {item["dimension"]: item for item in record["observations"]}
                by_dim["NUMERIC_VALUE"] = obs("NUMERIC_VALUE", "INCORRECT", "PDF_VERIFIED_SEPARATOR_ONLY")
                record["observations"] = [by_dim[d] for d in DIMENSIONS]
                record["recovery_hypotheses"].append(hyp(
                    f"{row['blind_id']}:REPRESENTATION_NORMALIZATION:NUMERIC_VALUE", "REPRESENTATION_NORMALIZATION", ["NUMERIC_VALUE"], "CONFIRMED",
                    [{"condition_type": "DIGIT_PRESERVING_NORMALIZATION"}], "PDF_VERIFIED_NUMERIC_SEPARATOR",
                ))
            record["potential_sufficiency"] = {"status": "RECOVERABLE_IF_ALL_CONDITIONS_MET", "chunk_ids": [row["chunk_id"]], "required_hypothesis_ids": [h["hypothesis_id"] for h in record["recovery_hypotheses"]]}
            record["annotation_status"], record["review_priority"] = "STRUCTURED_CONFIRMED", "CONFIRMED_PLAN"
            record["provenance"]["adjudication_review_status"] = "HUMAN_ADJUDICATED"

        elif hard_negative and not groups:
            record["potential_sufficiency"]["status"] = "NOT_RECOVERABLE_UNDER_REGISTERED_OPERATIONS"
            record["annotation_status"] = "STRUCTURED_NOT_RECOVERABLE"

        records.append(record)

    if len({row["blind_id"] for row in records}) != 146:
        raise ValueError("duplicate or missing blind_id")
    if any({item["dimension"] for item in row["observations"]} != set(DIMENSIONS) for row in records):
        raise ValueError("each record must contain all eight dimensions")
    OUT.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in records), encoding="utf-8")

    pool_post, lock_post = sha256(POOL), sha256(LOCK)
    if (pool_pre, lock_pre) != (pool_post, lock_post):
        raise ValueError("frozen files changed during build")

    annotation = Counter(row["annotation_status"] for row in records)
    sufficiency = Counter(row["potential_sufficiency"]["status"] for row in records)
    hypothesis_status = Counter(h["status"] for row in records for h in row["recovery_hypotheses"])
    operations = Counter(h["operation_family"] for row in records for h in row["recovery_hypotheses"])
    priorities = Counter(row["review_priority"] for row in records)
    observation_states = Counter(
        item["state"] for row in records for item in row["observations"]
    )
    review_statuses = Counter(
        row["provenance"]["adjudication_review_status"] for row in records
    )
    temporal_assessment_statuses = Counter(
        row["potential_sufficiency"]["temporal_only_assessment"]["status"]
        for row in records
        if "temporal_only_assessment" in row["potential_sufficiency"]
    )
    confirmed_plans = sum(row["potential_sufficiency"]["status"] == "RECOVERABLE_IF_ALL_CONDITIONS_MET" for row in records)
    unresolved = sum(row["potential_sufficiency"]["status"] in {"RECOVERY_PATH_NOT_ASSESSED", "RECOVERY_PATH_NOT_YET_CONFIRMED"} for row in records)
    metadata = {
        "protocol": "RQ2_RECOVERY_ELIGIBILITY_METHOD_NEUTRAL_V2.1",
        "scope": "ALL_146_PARTIAL_PAIRS", "record_count": 146, "unique_blind_id_count": 146,
        "structured_observation_record_count": 146,
        "annotation_status_counts": dict(annotation), "potential_sufficiency_counts": dict(sufficiency),
        "hypothesis_status_counts": dict(hypothesis_status), "operation_family_counts": dict(operations),
        "review_priority_counts": dict(priorities),
        "observation_state_counts": dict(observation_states),
        "adjudication_review_status_counts": dict(review_statuses),
        "temporal_only_assessment_counts": dict(temporal_assessment_statuses),
        "confirmed_recoverable_record_count": confirmed_plans,
        "confirmed_hypothesis_count": hypothesis_status["CONFIRMED"],
        "not_assessed_record_count": unresolved,
        "method_outputs_used": False, "annotator_count": 1, "independent_second_review_required": False,
        "confirmed_plan_evaluation_ready": (
            temporal_assessment_statuses["NOT_ASSESSED"] == 0
        ),
        "non_temporal_confirmed_plan_evaluation_ready": True,
        "realized_temporal_evaluation_ready": (
            temporal_assessment_statuses["NOT_ASSESSED"] == 0
        ),
        "evaluation_ready": False,
        "blocking_reason": f"{unresolved} records remain NOT_ASSESSED or NOT_YET_CONFIRMED; fail closed",
        "q017_consistency": {
            "registered_rule": True, "application_human_approved": True,
            "operands_independently_verified": True, "included_in_human_support_sets": True,
            "included_in_draft_support_sets": False, "draft_history_preserved": True,
        },
        "frozen_integrity": {"pool_pre": pool_pre, "pool_post": pool_post, "lock_pre": lock_pre, "lock_post": lock_post, "unchanged": True},
        "input_sha256": {
            str(WORKLIST.relative_to(ROOT)).replace("\\", "/"): sha256(WORKLIST),
            str(LEGACY_AUDIT.relative_to(ROOT)).replace("\\", "/"): sha256(LEGACY_AUDIT),
            str(TEMPORAL_ONLY_ADJUDICATION.relative_to(ROOT)).replace("\\", "/"): sha256(TEMPORAL_ONLY_ADJUDICATION),
            str(UNIT_SUPPORT.relative_to(ROOT)).replace("\\", "/"): sha256(UNIT_SUPPORT),
            str(INFERENCE_AUDIT.relative_to(ROOT)).replace("\\", "/"): sha256(INFERENCE_AUDIT),
            str(RULES.relative_to(ROOT)).replace("\\", "/"): sha256(RULES),
        },
        "output_sha256": sha256(OUT),
    }
    MANIFEST.write_text(json.dumps(metadata, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    hypothesis_table = "\n".join(
        f"| {row['query_id']}/{row['unit_id']}/{row['display_id']} | "
        f"`{item['operation_family']}` | {', '.join(item['target_dimensions'])} | "
        f"`{item['status']}` |"
        for row in records for item in row["recovery_hypotheses"]
    )
    temporal_mapping_table = "\n".join(
        f"| {row['query_id']}/{row['unit_id']}/{row['display_id']} | "
        + "; ".join(
            f"value_index {item['value_index']}: `{item['raw_value']}` → "
            f"`{item['source_period']['label']}`"
            for item in row.get("source_derived_value_period_mapping", [])
        )
        + " |"
        for row in sorted(
            legacy.values(),
            key=lambda item: (item["query_id"], item["unit_id"], item["display_id"]),
        )
        if row.get("decision") == "ELIGIBLE_UNIQUE_TEMPORAL_MAPPING"
    )
    REPORT.write_text(f"""# RQ2 source eligibility và recovery — báo cáo tổng hợp cuối

**Phiên bản protocol:** `RQ2_RECOVERY_ELIGIBILITY_METHOD_NEUTRAL_V2.1`  
**Phạm vi:** tổng hợp toàn bộ các giai đoạn xây dựng source eligibility và recovery eligibility.  
**Trạng thái:** 146/146 pair `PARTIAL` đã có biểu diễn có cấu trúc; realized temporal evaluation đã sẵn sàng cho các ca được duyệt; oracle đa cơ chế chưa được mở cho các ca chưa đánh giá.

## 1. Vai trò trong RQ2

- Raw Representation/Unit/Query Sufficiency và First Sufficient Rank sử dụng Gold support ở trạng thái raw, không dùng source eligibility.
- Source eligibility ghi nhận liệu bằng chứng nguồn có cho phép một thao tác khôi phục cụ thể hay không; nó không phải kết quả recovery thực tế của phương pháp.
- Realized Temporal Recovery chỉ ghi công khi temporal hypothesis đã xác nhận, temporal-only assessment cho phép, và output thực tế khôi phục đúng mapping nguồn.
- Oracle đa cơ chế chỉ được tính cho recovery plan đã xác nhận đầy đủ. Record chưa đánh giá luôn fail closed.

Protocol có hiệu lực duy nhất là `RECOVERY_ELIGIBILITY_PROTOCOL.md`. Báo cáo này thay thế các báo cáo và hướng dẫn theo từng giai đoạn trước đây.

## 2. Giai đoạn 1 — worklist độc lập với phương pháp

Worklist được dựng từ toàn bộ 146 pair `PARTIAL`, không chọn theo prediction hoặc thành công của SG-STR/B1/B2. Quy trình chỉ dùng frozen candidate, pair/unit support annotation, PDF và quyết định người chú giải. Gold không được suy ra từ output phương pháp.

| Hạng mục | Số lượng |
|---|---:|
| Pair labels toàn bộ | 4.650 |
| Pair `PARTIAL` đưa vào worklist | 146 |
| Query–unit | 86 |
| Unique candidate chunks | 85 |
| `table_row` | 67 |
| `text` | 79 |

Audit temporal ban đầu áp dụng tiêu chí nghiêm ngặt: candidate phải có đúng target/value và các thành phần phi thời gian bắt buộc; PDF chỉ xác minh ánh xạ value–column–period, không bổ sung claim còn thiếu. Kết quả có 13 temporal-positive và 133 temporal-negative. Sáu pair `text` từng được xem xét không đạt temporal-only vì thiếu điều kiện phi thời gian như đơn vị/hệ số trong candidate.

## 3. Giai đoạn 2 — temporal source adjudication

Mười ba ánh xạ temporal được xác minh từ nguồn, không suy ngược từ query:

| Pair | Ánh xạ nguồn đã duyệt |
|---|---|
{temporal_mapping_table}

Các quyết định này chỉ xác nhận khả năng khôi phục temporal mapping. Chúng không tự động biến candidate thành sufficient và không thay thế output recovery thực tế.

## 4. Giai đoạn 3 — tái phân loại recovery V2.1

| Hạng mục | Số lượng |
|---|---:|
| Pair PARTIAL | 146 |
| Pair đủ 8 observation có cấu trúc | 146 |
| Observation `NOT_APPLICABLE` | {observation_states['NOT_APPLICABLE']} |
| Record `HUMAN_ADJUDICATED` | {review_statuses['HUMAN_ADJUDICATED']} |
| Record `MIGRATED_UNREVIEWED` | {review_statuses['MIGRATED_UNREVIEWED']} |
| Temporal-only `NOT_ASSESSED` | {temporal_assessment_statuses['NOT_ASSESSED']} |
| Recovery hypotheses | {sum(hypothesis_status.values())} |
| Hypotheses CONFIRMED | {hypothesis_status['CONFIRMED']} |
| Confirmed recovery plans | {confirmed_plans} |
| NOT_RECOVERABLE theo operation đã đăng ký | {sufficiency['NOT_RECOVERABLE_UNDER_REGISTERED_OPERATIONS']} |
| NOT_ASSESSED/NOT_YET_CONFIRMED | {unresolved} |

Có 30 recovery hypotheses: 13 temporal mappings, ba rule-based derivations, một numeric normalization và 13 hypotheses chưa đánh giá của sáu record nhiều thiếu sót. Có 17 hypotheses `CONFIRMED` nhưng chỉ 16 confirmed plans vì Q026/U2/C27 cần đồng thời rule mã 440→280 và chuẩn hóa dấu phân nhóm.

| Pair | Operation | Dimension | Trạng thái |
|---|---|---|---|
{hypothesis_table}

Q017/U1/C21 được xác nhận bằng rule registry, application `Q017_U1_APPLICATION_01`, pair review, human support và audit ba toán hạng. Trạng thái lịch sử `included_in_draft_support_sets=false` vẫn được giữ; singleton chỉ được chấp nhận qua application đã duyệt, không phải tự động vì xuất hiện trong `human_support_sets`.

Sáu structured-deficits records tách riêng temporal, unit/scale và identifier normalization. Membership trong nhóm nhiều chunk chỉ được ghi ở `representation_support_context`, không biến singleton thành recoverable. Trong 124 legacy records, chỉ ca thiếu target/value hoặc sai claim rõ ràng trong phạm vi operation đã đăng ký mới được chốt `NOT_RECOVERABLE_UNDER_REGISTERED_OPERATIONS`; ca chưa có operation kiểm tra được vẫn `NOT_ASSESSED`.

## 5. Giai đoạn 4 — temporal-only assessment

Trong 13 temporal hypotheses đã xác nhận:

| Trạng thái | Số lượng |
|---|---:|
| `SUFFICIENT_IF_TEMPORAL_CORRECT` | {temporal_assessment_statuses['SUFFICIENT_IF_TEMPORAL_CORRECT']} |
| `INSUFFICIENT_AFTER_TEMPORAL` | {temporal_assessment_statuses['INSUFFICIENT_AFTER_TEMPORAL']} |
| `NOT_ASSESSED` | {temporal_assessment_statuses['NOT_ASSESSED']} |

Q077/U1/C23 là ca `INSUFFICIENT_AFTER_TEMPORAL`: dù mapping kỳ có thể khôi phục, raw numeric representation `3.711347500232` vẫn cần numeric normalization ngoài temporal recovery. Q027/U1/C17 được sửa observation migration thành `NUMERIC_VALUE=PRESENT` vì PDF và candidate đã chứa đúng giá trị; blocker thực sự là temporal/header context.

Builder nối adjudication bằng `blind_id`, kiểm tra identity fields và fail closed khi thiếu, trùng hoặc dùng trạng thái không hợp lệ. `recovery_eligibility_annotation.jsonl` là artifact chuẩn được sinh lại từ builder, không phải file annotation thủ công.

## 6. Schema, evaluator và nguyên tắc chấm

- `NOT_APPLICABLE` được dùng cho `NUMERIC_VALUE` và `UNIT_SCALE` của 43 unit `NARRATIVE_ASSERTION`; đây là chiều ngoài evidence contract, không phải chiều chưa đánh giá.
- `provenance.adjudication_review_status` phân biệt {review_statuses['HUMAN_ADJUDICATED']} record đã có adjudication người dùng/nguồn với {review_statuses['MIGRATED_UNREVIEWED']} record chỉ được migration. Negative do migration không được trình bày như negative đã self-review.
- FULL và multi-chunk support tiếp tục được xác định ở cấp unit, không nhân đôi thành pair recovery.
- Confirmed recovery chỉ được credit khi method output thỏa mọi condition. Temporal plan còn yêu cầu `temporal_only_assessment.status=SUFFICIENT_IF_TEMPORAL_CORRECT`.
- `NOT_RECOVERABLE`, `NOT_ASSESSED`, `NOT_YET_CONFIRMED` và `INSUFFICIENT_AFTER_TEMPORAL` không tạo realized recovery; `NOT_ASSESSED` không phải nhãn âm.

Observation states:
```json
{json.dumps(dict(observation_states), ensure_ascii=False, indent=2)}
```

Adjudication review status:
```json
{json.dumps(dict(review_statuses), ensure_ascii=False, indent=2)}
```

Review priority:
```json
{json.dumps(dict(priorities), ensure_ascii=False, indent=2)}
```

Potential sufficiency:
```json
{json.dumps(dict(sufficiency), ensure_ascii=False, indent=2)}
```

## 7. Artifact còn giữ và chức năng

- `RECOVERY_ELIGIBILITY_PROTOCOL.md`: protocol cuối cùng và duy nhất.
- `blind_source_worklist.jsonl`: worklist 146 pair độc lập với phương pháp.
- `temporal_source_adjudication.jsonl`: quyết định temporal source ở giai đoạn audit.
- `temporal_only_assessment_worklist.jsonl` và `temporal_only_adjudication.jsonl`: dữ liệu đầu vào và quyết định temporal-only.
- `recovery_eligibility_annotation.jsonl`: artifact canonical hợp nhất.
- `recovery_eligibility_manifest.json`: counts, hashes và readiness flags.
- Các script/test còn lại tái lập worklist, merge annotation và kiểm tra evaluator.

## 8. Integrity, giới hạn và việc còn lại

1. Frozen pool/lock không đổi trước–sau build; method outputs không được dùng để sinh Gold.
2. Annotation do một annotator thực hiện và có prior method exposure; chưa có independent second review. Đây là giới hạn cần công bố, không phải blocker nếu nghiên cứu chỉ yêu cầu single-annotator protocol.
3. Còn 95 record observation-only và sáu record với 13 hypotheses chưa đánh giá. Chúng không được dùng cho oracle đa cơ chế hoặc realized recovery.
4. 29 record âm chỉ âm trong phạm vi operation đã đăng ký. Operation mới cần version annotation mới, không sửa ngầm V2.1.
5. `data/gold/rq2/manifest.json` vẫn giữ `support_mapping_final=false` và `evaluation_ready=false`; source eligibility readiness không tự khóa toàn bộ Gold RQ2.
6. Realized temporal evaluation có thể chạy cho 13 ca đã duyệt theo nguyên tắc fail closed; official multi-mechanism evaluation chưa sẵn sàng vì còn {unresolved} record chưa có operation-specific adjudication.

## 9. Phạm vi kết quả chính và phần mở rộng

Kết quả chính của RQ2 gồm raw Evidence Unit Coverage@k, Unit/Query Sufficiency@k, First Sufficient Rank và so sánh các ranking BM25, Hard/Soft Extracted, Hard/Soft SG-STR. Nhánh realized temporal chỉ ghi nhận output SG-STR thực tế trên các plan temporal đã duyệt. Hai nhóm kết quả này không yêu cầu hoàn tất 95 record chưa có recovery path cụ thể.

Oracle Recoverability đa cơ chế và realized recovery toàn diện được để thành phần mở rộng. Chúng chỉ được mở khi 95 `RECOVERY_PATH_NOT_ASSESSED` và sáu `RECOVERY_PATH_NOT_YET_CONFIRMED` đã được adjudicate theo operation cụ thể. Các record này không được xem là negative và không được nhận recovery credit trong kết quả chính hiện tại.
""", encoding="utf-8")
    print(json.dumps(metadata, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
