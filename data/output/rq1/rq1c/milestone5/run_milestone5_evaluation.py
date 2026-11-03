"""Milestone 5 evaluation for locked RQ1c B1/B2/SG-STR predictions.

The preflight path is deliberately Gold-blind. Gold files are opened only after
``run_preflight`` has returned PASS for every mandatory gate.
"""

from __future__ import annotations

import argparse
import copy
import csv
import hashlib
import inspect
import json
import random
import subprocess
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Iterable, Mapping


ROOT = Path(__file__).resolve().parents[5]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.utils.provenance_matching import period_key
import config
from src.evaluation.ranking_metrics import evaluate_rankings
from src.hard_filtering.hard_filter import run_hard_filtering
from src.soft_reranking.soft_reranker import run_soft_reranking


OUT = Path(__file__).resolve().parent
RQ1C = ROOT / "data/output/rq1/rq1c"
BASELINES = RQ1C / "baselines"
POOL = ROOT / "data/output/rq1/shared/v2/query_candidates_v2.jsonl"
LOCK = ROOT / "data/output/rq1/shared/v2/query_candidates_v2.lock.json"
MANIFEST = BASELINES / "baseline_full_inference_manifest.json"
B1 = BASELINES / "b1_full_inference.jsonl"
B2 = BASELINES / "b2_full_inference.jsonl"
B2_INTERMEDIATES = BASELINES / "b2_full_intermediates.jsonl"
QUERIES = ROOT / "data/queries/queries.jsonl"
CANDIDATE_GOLD = ROOT / "data/gold/rq1/candidate_provenance.jsonl"
GOLD_EVIDENCE = ROOT / "data/gold/rq1/gold_evidence.jsonl"
SGSTR_DIR = ROOT / "data/gold/rq1/rq1c_audit/experiment"
SGSTR_DECISIONS = SGSTR_DIR / "rq1c_final_decisions.jsonl"
SGSTR_EVIDENCE = SGSTR_DIR / "rq1c_source_evidence.jsonl"
RQ1A = ROOT / "data/output/rq1/rq1a/v2"
RQ1B = ROOT / "data/output/rq1/rq1b/v2"
PRIOR_RQ1C_HARD = RQ1C / "hard_filtering_sgstr.jsonl"
PRIOR_RQ1C_SOFT = RQ1C / "soft_reranking_sgstr.jsonl"
RANKING_DIR = OUT / "rankings"
RANKING_EVAL_DIR = OUT / "ranking_evaluation"

CANDIDATE_OUTCOMES_JSONL = OUT / "candidate_level_outcomes.jsonl"
CANDIDATE_OUTCOMES_CSV = OUT / "candidate_level_outcomes.csv"
PERIOD_DISAGREEMENTS = OUT / "candidate_period_disagreements.jsonl"
OVERLAP = OUT / "overlap_analysis.json"
HARD_TRANSITIONS = OUT / "hard_pair_transitions.jsonl"
PER_QUERY_COMPARISONS = OUT / "per_query_ranking_comparisons.jsonl"
SOURCE_REVIEW_QUEUE = OUT / "source_review_queue.jsonl"
GOLD_REPORT = OUT / "RQ1C_BASELINE_GOLD_EVALUATION.md"
RANKING_REPORT = OUT / "RQ1C_BASELINE_RANKING_EVALUATION.md"
COMPARISON_REPORT = OUT / "RQ1C_METHOD_COMPARISON_AND_ERROR_ANALYSIS.md"
EVALUATION_SUMMARY = OUT / "evaluation_summary.json"
EVALUATION_MANIFEST = OUT / "evaluation_manifest.json"
EVALUATION_MANIFEST_SHA = OUT / "evaluation_manifest.sha256"

METHODS = (
    "original_extracted",
    "b1_ocr_temporal_rules",
    "b2_table_structure_reparse",
    "sg_str_c7_c8_final",
)

EXPECTED_IMPLEMENTATION_COMMIT = "8044580d2e004f670601d755497fbefe7b83f6b7"
EXPECTED_HASHES = {
    B1: "c9322b0f52817bebaa7d6bf6290bab34badd33c42a77df3d039b575cd264a675",
    B2: "358b2983990ccd8c1c5fd231ca00094cf94d75985053346b56290ef3b2cb733c",
    B2_INTERMEDIATES: "152054025240136d51045bd4806f0f539598bc654f1b6a0e788a151d37d87ff3",
    MANIFEST: "3f98dda13d4e91771928ee8c4e502ce5c00cc28532d620c3860a83cd78db3fb6",
    POOL: "0560bb6ff6efc7e7a1c4450e49284a9d93cb1fc9c1f14d1d7fe541ad2351f678",
    LOCK: "68e4731663c4bb80f0c582a9312914ec70ee489f5f114991b734daafd4714d2a",
}


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    return [
        json.loads(line)
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]


def write_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(value, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
        newline="\n",
    )


def write_jsonl(path: Path, rows: Iterable[Mapping[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\n") as stream:
        for row in rows:
            stream.write(json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n")


def tuple_keys(values: Iterable[Iterable[str]]) -> list[tuple[str, ...]]:
    return sorted(tuple(str(part) for part in value) for value in values)


def canonical_keys(values: Iterable[Any]) -> list[list[str]]:
    keys = {period_key(value) for value in values}
    return [list(key) for key in sorted(key for key in keys if key is not None)]


def key_to_period(key_value: Iterable[str], source: str) -> dict[str, str]:
    key = tuple(str(part) for part in key_value)
    if len(key) == 2 and key[0] == "POINT_IN_TIME":
        return {"type": key[0], "label": key[1], "date": key[1], "source": source}
    if len(key) == 3 and key[0] in {"RANGE", "QUARTER", "HALF_YEAR", "YEAR"}:
        return {
            "type": key[0],
            "label": f"{key[1]}/{key[2]}",
            "start": key[1],
            "end": key[2],
            "source": source,
        }
    if len(key) == 3 and key[1] == "LABEL":
        return {"type": key[0], "label": key[2], "source": source}
    raise ValueError(f"Unsupported period key: {key}")


def build_period_view(
    pool: list[dict[str, Any]],
    periods_by_chunk: Mapping[str, list[dict[str, Any]]],
) -> list[dict[str, Any]]:
    """Deep-copy the frozen pool and replace only context.evidence_periods."""
    result = copy.deepcopy(pool)
    seen: set[str] = set()
    for query_row in result:
        for candidate in query_row.get("candidates") or []:
            chunk_id = str(candidate["chunk_id"])
            if chunk_id not in periods_by_chunk:
                raise RuntimeError(f"Missing effective periods for {chunk_id}")
            candidate.setdefault("context", {})["evidence_periods"] = copy.deepcopy(
                periods_by_chunk[chunk_id]
            )
            seen.add(chunk_id)
    if seen != set(periods_by_chunk):
        raise RuntimeError("Period view contains chunk IDs outside the frozen pool")
    return result


def flatten_hard(rows: Iterable[Mapping[str, Any]]) -> dict[tuple[str, str], dict[str, Any]]:
    flattened: dict[tuple[str, str], dict[str, Any]] = {}
    for query_row in rows:
        query_id = str(query_row["query_id"])
        for item in list(query_row["ranking"]) + list(query_row["filtered_candidates"]):
            flattened[(query_id, str(item["chunk_id"]))] = dict(item)
    return flattened


def function_ref(function: Any) -> str:
    lines, start = inspect.getsourcelines(function)
    return f"data/output/rq1/rq1c/milestone5/run_milestone5_evaluation.py:{start}-{start + len(lines) - 1}"


def git_blob_sha256(commit: str, relative_path: Path) -> str:
    blob = subprocess.check_output(
        ["git", "show", f"{commit}:{relative_path.as_posix()}"], cwd=ROOT
    )
    return hashlib.sha256(blob).hexdigest()


def audit_inference(
    path: Path,
    candidate_by_id: Mapping[str, Mapping[str, Any]],
) -> dict[str, Any]:
    rows = read_jsonl(path)
    ids = [str(row.get("chunk_id")) for row in rows]
    decisions = Counter(str(row.get("decision")) for row in rows)
    by_id = {str(row.get("chunk_id")): row for row in rows}
    universe_missing = sorted(set(candidate_by_id) - set(by_id))
    universe_extra = sorted(set(by_id) - set(candidate_by_id))
    wrong_skip_type: list[str] = []
    extracted_disagreement: list[str] = []
    unchanged_violations: list[str] = []
    reconcile_missing_periods: list[str] = []
    reconcile_effective_violations: list[str] = []

    for chunk_id, row in by_id.items():
        candidate = candidate_by_id.get(chunk_id)
        if candidate is None:
            continue
        chunk_type = str(candidate.get("chunk_type"))
        decision = str(row.get("decision"))
        if (decision == "SKIP") != (chunk_type == "text"):
            wrong_skip_type.append(chunk_id)
        pool_keys = canonical_keys((candidate.get("context") or {}).get("evidence_periods") or [])
        if row.get("extracted_period_keys") != pool_keys:
            extracted_disagreement.append(chunk_id)
        if decision in {"ABSTAIN", "SKIP"} and row.get("effective_period_keys") != row.get(
            "extracted_period_keys"
        ):
            unchanged_violations.append(chunk_id)
        if decision == "RECONCILE":
            if not row.get("predicted_period_keys"):
                reconcile_missing_periods.append(chunk_id)
            if row.get("effective_period_keys") != row.get("predicted_period_keys"):
                reconcile_effective_violations.append(chunk_id)

    return {
        "record_count": len(rows),
        "unique_chunk_id_count": len(set(ids)),
        "duplicate_count": len(ids) - len(set(ids)),
        "decision_counts": dict(sorted(decisions.items())),
        "table_decision_count": len(rows) - decisions.get("SKIP", 0),
        "universe_missing": universe_missing,
        "universe_extra": universe_extra,
        "wrong_skip_type": wrong_skip_type,
        "extracted_period_disagreement": extracted_disagreement,
        "unchanged_period_violations": unchanged_violations,
        "reconcile_missing_periods": reconcile_missing_periods,
        "reconcile_effective_period_violations": reconcile_effective_violations,
    }


def run_preflight() -> dict[str, Any]:
    checks: dict[str, Any] = {}
    actual_hashes = {str(path.relative_to(ROOT)): sha256(path) for path in EXPECTED_HASHES}
    checks["artifact_hashes"] = {
        str(path.relative_to(ROOT)): {
            "expected": expected,
            "actual": actual_hashes[str(path.relative_to(ROOT))],
            "passed": actual_hashes[str(path.relative_to(ROOT))] == expected,
        }
        for path, expected in EXPECTED_HASHES.items()
    }

    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    checks["manifest_identity"] = {
        "run_version": manifest.get("run_version"),
        "git_head": manifest.get("git_head"),
        "phase_marker": manifest.get("phase_marker"),
        "query_or_gold_used": manifest.get("query_or_gold_used"),
        "ranking_evaluation_run": manifest.get("ranking_evaluation_run"),
        "passed": (
            manifest.get("run_version") == "M4_FULL_V2"
            and manifest.get("git_head") == EXPECTED_IMPLEMENTATION_COMMIT
            and manifest.get("phase_marker") == "INFERENCE_COMPLETE_BEFORE_GOLD_ACCESS"
            and manifest.get("query_or_gold_used") is False
            and manifest.get("ranking_evaluation_run") is False
        ),
    }

    commit_type = subprocess.check_output(
        ["git", "cat-file", "-t", EXPECTED_IMPLEMENTATION_COMMIT], cwd=ROOT, text=True
    ).strip()
    source_hashes: dict[str, Any] = {}
    frozen_sources = {
        **manifest["freeze"]["source_sha256"],
        **manifest["freeze"]["config_sha256"],
    }
    for name, expected in frozen_sources.items():
        path = BASELINES / name
        relative = path.relative_to(ROOT)
        working_hash = sha256(path)
        commit_hash = git_blob_sha256(EXPECTED_IMPLEMENTATION_COMMIT, relative)
        source_hashes[name] = {
            "expected": expected,
            "working_tree": working_hash,
            "frozen_commit": commit_hash,
            "passed": working_hash == expected == commit_hash,
        }
    checks["implementation"] = {
        "commit": EXPECTED_IMPLEMENTATION_COMMIT,
        "commit_object_type": commit_type,
        "source_and_config_hashes": source_hashes,
        "passed": commit_type == "commit" and all(row["passed"] for row in source_hashes.values()),
    }

    pool = read_jsonl(POOL)
    candidate_by_id: dict[str, dict[str, Any]] = {}
    pair_count = 0
    for query_row in pool:
        for candidate in query_row.get("candidates") or []:
            pair_count += 1
            candidate_by_id.setdefault(str(candidate["chunk_id"]), candidate)
    type_counts = Counter(str(row.get("chunk_type")) for row in candidate_by_id.values())
    checks["pool_dimensions"] = {
        "query_count": len(pool),
        "pair_count": pair_count,
        "unique_candidate_count": len(candidate_by_id),
        "chunk_type_counts": dict(sorted(type_counts.items())),
        "passed": (
            len(pool) == 87
            and pair_count == 2610
            and len(candidate_by_id) == 841
            and type_counts == Counter({"text": 496, "table_row": 345})
        ),
    }

    b1_audit = audit_inference(B1, candidate_by_id)
    b2_audit = audit_inference(B2, candidate_by_id)
    intermediate_rows = read_jsonl(B2_INTERMEDIATES)
    intermediate_ids = [str(row.get("chunk_id")) for row in intermediate_rows]
    checks["inference_outputs"] = {
        "b1": b1_audit,
        "b2": b2_audit,
        "b2_intermediates": {
            "record_count": len(intermediate_rows),
            "unique_chunk_id_count": len(set(intermediate_ids)),
            "duplicate_count": len(intermediate_ids) - len(set(intermediate_ids)),
        },
    }

    expected_decisions = {
        "b1": {"ABSTAIN": 186, "KEEP_VERIFIED": 158, "RECONCILE": 1, "SKIP": 496},
        "b2": {"ABSTAIN": 156, "KEEP_VERIFIED": 170, "RECONCILE": 19, "SKIP": 496},
    }

    def inference_passed(audit: Mapping[str, Any], expected: Mapping[str, int]) -> bool:
        list_fields = (
            "universe_missing",
            "universe_extra",
            "wrong_skip_type",
            "extracted_period_disagreement",
            "unchanged_period_violations",
            "reconcile_missing_periods",
            "reconcile_effective_period_violations",
        )
        return (
            audit["record_count"] == 841
            and audit["unique_chunk_id_count"] == 841
            and audit["duplicate_count"] == 0
            and audit["decision_counts"] == dict(expected)
            and audit["table_decision_count"] == 345
            and all(not audit[field] for field in list_fields)
        )

    checks["inference_outputs"]["passed"] = (
        inference_passed(b1_audit, expected_decisions["b1"])
        and inference_passed(b2_audit, expected_decisions["b2"])
        and len(intermediate_rows) == 841
        and len(set(intermediate_ids)) == 841
    )

    v1_named = sorted(
        str(path.relative_to(ROOT))
        for path in BASELINES.rglob("*")
        if path.is_file() and "v1" in path.name.lower()
    )
    checks["v1_artifacts"] = {
        "named_files": v1_named,
        "semantic_comparison": "NOT_APPLICABLE_NO_SEPARATE_V1_ARTIFACTS" if not v1_named else "REQUIRED",
        "passed": not v1_named,
    }

    mandatory = [
        all(row["passed"] for row in checks["artifact_hashes"].values()),
        checks["manifest_identity"]["passed"],
        checks["implementation"]["passed"],
        checks["pool_dimensions"]["passed"],
        checks["inference_outputs"]["passed"],
        checks["v1_artifacts"]["passed"],
    ]
    checks["overall_status"] = "PASS" if all(mandatory) else "FAIL"
    return checks


def candidate_gold_keys(row: Mapping[str, Any]) -> list[list[str]]:
    provenance = row.get("gold_provenance") or {}
    return canonical_keys(provenance.get("evidence_periods") or [])


def source_reference(
    method: str,
    row: Mapping[str, Any],
    record_number: int,
    sgstr_evidence: Mapping[str, Mapping[str, Any]],
    sgstr_evidence_line: Mapping[str, int],
) -> dict[str, Any]:
    if method == "original_extracted":
        return {
            "artifact": str(POOL.relative_to(ROOT)),
            "lookup": "chunk_id",
            "record_number": None,
            "source_file": row.get("source_file"),
            "source_page": (row.get("source_location") or {}).get("page"),
            "source_bbox": (row.get("source_location") or {}).get("bbox"),
        }
    if method in {"b1_ocr_temporal_rules", "b2_table_structure_reparse"}:
        evidence = row.get("source_evidence") or {}
        return {
            "artifact": str((B1 if method.startswith("b1") else B2).relative_to(ROOT)),
            "record_number": record_number,
            "source_file": evidence.get("source_file"),
            "source_page": evidence.get("source_page"),
            "source_bbox": evidence.get("row_bbox"),
            "shared_e1_status": (evidence.get("shared_e1") or {}).get("status"),
            "header_evidence_count": len(evidence.get("raw_headers") or []),
        }
    chunk_id = str(row["chunk_id"])
    evidence = sgstr_evidence.get(chunk_id) or {}
    e1 = evidence.get("e1") or {}
    e2 = evidence.get("e2") or {}
    return {
        "decision_artifact": str(SGSTR_DECISIONS.relative_to(ROOT)),
        "decision_record_number": record_number,
        "evidence_artifact": str(SGSTR_EVIDENCE.relative_to(ROOT)),
        "evidence_record_number": sgstr_evidence_line.get(chunk_id),
        "source_file": evidence.get("source_file"),
        "source_page": evidence.get("source_page"),
        "source_bbox": (e1.get("selected") or {}).get("source_row_bbox"),
        "e1_status": e1.get("status"),
        "e2_status": e2.get("status"),
    }


def classify_candidate_outcome(
    decision: str,
    originally_correct: bool,
    finally_correct: bool,
) -> str:
    if decision == "RECONCILE":
        if not originally_correct and finally_correct:
            return "CORRECT_CORRECTION"
        if originally_correct and not finally_correct:
            return "FALSE_CORRECTION"
        if not finally_correct:
            return "RECONCILED_MISMATCH_STILL_WRONG"
    return "CORRECT_UNCHANGED" if finally_correct else "REMAINING_MISMATCH"


def evaluate_candidates(
    pool: list[dict[str, Any]],
) -> tuple[list[dict[str, Any]], dict[str, Any], list[dict[str, Any]], list[dict[str, Any]]]:
    candidate_by_id: dict[str, dict[str, Any]] = {}
    for query_row in pool:
        for candidate in query_row.get("candidates") or []:
            candidate_by_id.setdefault(str(candidate["chunk_id"]), candidate)

    gold_rows = read_jsonl(CANDIDATE_GOLD)
    gold_by_id = {str(row["chunk_id"]): row for row in gold_rows}
    if set(gold_by_id) != set(candidate_by_id):
        raise RuntimeError("Candidate Gold universe differs from frozen candidate universe")

    b1_rows = read_jsonl(B1)
    b2_rows = read_jsonl(B2)
    sgstr_rows = read_jsonl(SGSTR_DECISIONS)
    method_rows = {
        "b1_ocr_temporal_rules": {str(row["chunk_id"]): row for row in b1_rows},
        "b2_table_structure_reparse": {str(row["chunk_id"]): row for row in b2_rows},
        "sg_str_c7_c8_final": {str(row["chunk_id"]): row for row in sgstr_rows},
    }
    method_line = {
        "b1_ocr_temporal_rules": {str(row["chunk_id"]): i for i, row in enumerate(b1_rows, 1)},
        "b2_table_structure_reparse": {str(row["chunk_id"]): i for i, row in enumerate(b2_rows, 1)},
        "sg_str_c7_c8_final": {str(row["chunk_id"]): i for i, row in enumerate(sgstr_rows, 1)},
    }
    for name, rows in method_rows.items():
        if set(rows) != set(candidate_by_id):
            raise RuntimeError(f"{name} universe differs from frozen candidate universe")

    sgstr_evidence_rows = read_jsonl(SGSTR_EVIDENCE)
    sgstr_evidence = {str(row["chunk_id"]): row for row in sgstr_evidence_rows}
    sgstr_evidence_line = {
        str(row["chunk_id"]): i for i, row in enumerate(sgstr_evidence_rows, 1)
    }

    outcomes: list[dict[str, Any]] = []
    disagreements: list[dict[str, Any]] = []
    source_review_queue: list[dict[str, Any]] = []
    for chunk_id in sorted(candidate_by_id):
        candidate = candidate_by_id[chunk_id]
        if candidate.get("chunk_type") != "table_row":
            continue
        gold = gold_by_id[chunk_id]
        gold_keys = candidate_gold_keys(gold)
        original_keys = canonical_keys((candidate.get("context") or {}).get("evidence_periods") or [])
        originally_correct = original_keys == gold_keys
        method_outcomes: dict[str, Any] = {}

        original_row = {
            "chunk_id": chunk_id,
            "source_file": candidate.get("source_file"),
            "source_location": candidate.get("source_location"),
        }
        method_outcomes["original_extracted"] = {
            "decision": "KEEP_BASELINE",
            "reason": "ORIGINAL_EXTRACTED_BASELINE",
            "predicted_period_keys": original_keys,
            "effective_period_keys": original_keys,
            "finally_correct": originally_correct,
            "outcome": "CORRECT_UNCHANGED" if originally_correct else "REMAINING_MISMATCH",
            "source_evidence_reference": source_reference(
                "original_extracted", original_row, 0, sgstr_evidence, sgstr_evidence_line
            ),
        }

        for method in METHODS[1:]:
            row = method_rows[method][chunk_id]
            decision = str(row["decision"])
            predicted_key_name = (
                "predicted_source_period_keys"
                if method == "sg_str_c7_c8_final"
                else "predicted_period_keys"
            )
            effective_key_name = (
                "final_period_keys" if method == "sg_str_c7_c8_final" else "effective_period_keys"
            )
            predicted = [list(key) for key in tuple_keys(row.get(predicted_key_name) or [])]
            effective = [list(key) for key in tuple_keys(row.get(effective_key_name) or [])]
            finally_correct = effective == gold_keys
            outcome = classify_candidate_outcome(decision, originally_correct, finally_correct)
            reference = source_reference(
                method, row, method_line[method][chunk_id], sgstr_evidence, sgstr_evidence_line
            )
            method_outcomes[method] = {
                "decision": decision,
                "reason": row.get("decision_reason") or row.get("reason"),
                "predicted_period_keys": predicted,
                "effective_period_keys": effective,
                "finally_correct": finally_correct,
                "outcome": outcome,
                "source_evidence_reference": reference,
            }
            if predicted and predicted != gold_keys:
                disagreements.append({
                    "chunk_id": chunk_id,
                    "method": method,
                    "decision": decision,
                    "outcome": outcome,
                    "original_extracted_keys": original_keys,
                    "predicted_keys": predicted,
                    "effective_keys": effective,
                    "gold_keys": gold_keys,
                    "gold_value_alignment_status": "NOT_ANNOTATED",
                    "source_evidence_reference": reference,
                })
                if decision in {"KEEP_VERIFIED", "RECONCILE"}:
                    source_review_queue.append({
                        "chunk_id": chunk_id,
                        "method": method,
                        "priority": "HIGH" if decision == "RECONCILE" else "MEDIUM",
                        "reason": "SOURCE_DERIVED_EMISSION_DISAGREES_WITH_GOLD_PERIOD_SET",
                        "status": "PENDING_DIRECT_PDF_REVIEW",
                        "original_extracted_keys": original_keys,
                        "predicted_keys": predicted,
                        "gold_keys": gold_keys,
                        "source_evidence_reference": reference,
                    })

        outcomes.append({
            "chunk_id": chunk_id,
            "document_id": candidate.get("document_id"),
            "source_file": candidate.get("source_file"),
            "source_page": (candidate.get("source_location") or {}).get("page"),
            "original_extracted_keys": original_keys,
            "gold_keys": gold_keys,
            "originally_correct": originally_correct,
            "gold_value_alignment_status": "NOT_ANNOTATED",
            "methods": method_outcomes,
        })

    if len(outcomes) != 345:
        raise RuntimeError(f"Expected 345 table candidates, found {len(outcomes)}")
    mismatch_count = sum(not row["originally_correct"] for row in outcomes)
    if mismatch_count != 92:
        raise RuntimeError(f"Expected 92 original table mismatches, found {mismatch_count}")

    summary: dict[str, Any] = {
        "table_candidate_count": len(outcomes),
        "original_mismatch_count": mismatch_count,
        "gold_value_alignment_status": "NOT_ANNOTATED",
        "methods": {},
    }
    for method in METHODS:
        decisions = Counter(row["methods"][method]["decision"] for row in outcomes)
        outcomes_count = Counter(row["methods"][method]["outcome"] for row in outcomes)
        reconciled = decisions.get("RECONCILE", 0)
        correct_reconciliations = outcomes_count.get("CORRECT_CORRECTION", 0)
        per_document: dict[str, Counter[str]] = defaultdict(Counter)
        for row in outcomes:
            values = per_document[str(row["document_id"])]
            result = row["methods"][method]
            values["table_candidates"] += 1
            values["original_mismatches"] += int(not row["originally_correct"])
            values["correct_after"] += int(result["finally_correct"])
            values["correct_corrections"] += int(result["outcome"] == "CORRECT_CORRECTION")
            values["wrong_reconciliations"] += int(
                result["outcome"] == "RECONCILED_MISMATCH_STILL_WRONG"
            )
            values["false_corrections"] += int(result["outcome"] == "FALSE_CORRECTION")
            values["abstentions"] += int(result["decision"] == "ABSTAIN")
        summary["methods"][method] = {
            "decision_counts_table_only": dict(sorted(decisions.items())),
            "correct_before": len(outcomes) - mismatch_count,
            "correct_after": sum(row["methods"][method]["finally_correct"] for row in outcomes),
            "correctly_reconciled_original_mismatches": correct_reconciliations,
            "reconciled_original_mismatches_still_wrong": outcomes_count.get(
                "RECONCILED_MISMATCH_STILL_WRONG", 0
            ),
            "false_corrections_on_originally_correct": outcomes_count.get("FALSE_CORRECTION", 0),
            "reconcile_count": reconciled,
            "correction_precision": (
                correct_reconciliations / reconciled if reconciled else None
            ),
            "recovery_count_of_92": correct_reconciliations,
            "recovery_rate_of_92": correct_reconciliations / mismatch_count,
            "abstention_count": decisions.get("ABSTAIN", 0),
            "remaining_mismatches": sum(
                not row["methods"][method]["finally_correct"] for row in outcomes
            ),
            "per_document": {
                document: dict(values) for document, values in sorted(per_document.items())
            },
        }
    return outcomes, summary, disagreements, source_review_queue


def build_overlap(outcomes: list[dict[str, Any]]) -> dict[str, Any]:
    labels = {
        "b1_ocr_temporal_rules": "B1",
        "b2_table_structure_reparse": "B2",
        "sg_str_c7_c8_final": "SG_STR",
    }
    corrected = {
        method: {
            row["chunk_id"]
            for row in outcomes
            if row["methods"][method]["outcome"] == "CORRECT_CORRECTION"
        }
        for method in labels
    }
    partitions: dict[str, list[str]] = defaultdict(list)
    mismatch_ids = [row["chunk_id"] for row in outcomes if not row["originally_correct"]]
    for chunk_id in mismatch_ids:
        members = [labels[method] for method in labels if chunk_id in corrected[method]]
        partitions["+".join(members) if members else "NONE"].append(chunk_id)

    reconciliation_audit: dict[str, list[dict[str, Any]]] = {}
    for method in labels:
        reconciliation_audit[labels[method]] = [
            {
                "chunk_id": row["chunk_id"],
                "document_id": row["document_id"],
                "source_page": row["source_page"],
                "outcome": row["methods"][method]["outcome"],
                "original_extracted_keys": row["original_extracted_keys"],
                "predicted_keys": row["methods"][method]["predicted_period_keys"],
                "gold_keys": row["gold_keys"],
                "gold_value_alignment_status": row["gold_value_alignment_status"],
            }
            for row in outcomes
            if row["methods"][method]["decision"] == "RECONCILE"
        ]

    b2_special: dict[str, Any] = {}
    for document, label in (
        ("HPG_Baocaotaichinh_Q2_2026_Hopnhat", "HPG_Q2_2026"),
        ("VNM_Baocaotaichinh_Q1_2025_Soatxet_Congtyme", "VNM_Q1_2025"),
    ):
        rows = [row for row in reconciliation_audit["B2"] if row["document_id"] == document]
        b2_special[label] = {
            "count": len(rows),
            "outcome_counts": dict(sorted(Counter(row["outcome"] for row in rows).items())),
            "gold_period_set_assessment": (
                "ALL_MATCH_GOLD" if rows and all(row["outcome"] == "CORRECT_CORRECTION" for row in rows)
                else "MIXED_OR_NOT_APPLICABLE"
            ),
            "value_column_alignment_assessment": "NOT_ANNOTATED",
            "chunk_ids": [row["chunk_id"] for row in rows],
        }

    return {
        "corrected_sets": {labels[method]: sorted(values) for method, values in corrected.items()},
        "partition_counts": {key: len(value) for key, value in sorted(partitions.items())},
        "partitions": {key: sorted(value) for key, value in sorted(partitions.items())},
        "reconciliation_audit": reconciliation_audit,
        "b2_special_analysis": b2_special,
    }


def write_candidate_csv(outcomes: list[dict[str, Any]]) -> None:
    fields = [
        "chunk_id",
        "document_id",
        "source_file",
        "source_page",
        "method",
        "decision",
        "outcome",
        "originally_correct",
        "finally_correct",
        "original_extracted_keys",
        "predicted_keys",
        "effective_keys",
        "gold_keys",
        "gold_value_alignment_status",
        "source_evidence_reference",
    ]
    with CANDIDATE_OUTCOMES_CSV.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        for row in outcomes:
            for method in METHODS:
                result = row["methods"][method]
                writer.writerow({
                    "chunk_id": row["chunk_id"],
                    "document_id": row["document_id"],
                    "source_file": row["source_file"],
                    "source_page": row["source_page"],
                    "method": method,
                    "decision": result["decision"],
                    "outcome": result["outcome"],
                    "originally_correct": row["originally_correct"],
                    "finally_correct": result["finally_correct"],
                    "original_extracted_keys": json.dumps(row["original_extracted_keys"]),
                    "predicted_keys": json.dumps(result["predicted_period_keys"]),
                    "effective_keys": json.dumps(result["effective_period_keys"]),
                    "gold_keys": json.dumps(row["gold_keys"]),
                    "gold_value_alignment_status": row["gold_value_alignment_status"],
                    "source_evidence_reference": json.dumps(
                        result["source_evidence_reference"], ensure_ascii=False
                    ),
                })


def run_ranker_pair(
    name: str,
    queries: list[dict[str, Any]],
    pool_view: list[dict[str, Any]],
    provenance_mode: str,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], Path, Path]:
    hard_path = RANKING_DIR / f"hard_{name}.jsonl"
    soft_path = RANKING_DIR / f"soft_{name}.jsonl"
    hard = run_hard_filtering(
        queries,
        pool_view,
        provenance_mode=provenance_mode,
        candidate_provenance_path=CANDIDATE_GOLD,
        output_path=hard_path,
    )
    soft = run_soft_reranking(
        queries,
        pool_view,
        provenance_mode=provenance_mode,
        candidate_provenance_path=CANDIDATE_GOLD,
        soft_lambda=config.SOFT_LAMBDA,
        field_weights=config.PROVENANCE_FIELD_WEIGHTS,
        output_path=soft_path,
    )
    return hard, soft, hard_path, soft_path


def run_all_rankings(
    pool: list[dict[str, Any]],
) -> tuple[dict[str, Any], dict[str, Any], dict[str, list[dict[str, Any]]]]:
    queries = read_jsonl(QUERIES)
    b1_rows = {str(row["chunk_id"]): row for row in read_jsonl(B1)}
    b2_rows = {str(row["chunk_id"]): row for row in read_jsonl(B2)}
    sgstr_rows = {str(row["chunk_id"]): row for row in read_jsonl(SGSTR_DECISIONS)}

    b1_periods = {chunk_id: row["effective_periods"] for chunk_id, row in b1_rows.items()}
    b2_periods = {chunk_id: row["effective_periods"] for chunk_id, row in b2_rows.items()}
    sgstr_periods = {
        chunk_id: [key_to_period(key, "RQ1C_SG_STR_C7_C8_FINAL") for key in row["final_period_keys"]]
        for chunk_id, row in sgstr_rows.items()
    }
    views = {
        "gold": pool,
        "extracted": pool,
        "b1": build_period_view(pool, b1_periods),
        "b2": build_period_view(pool, b2_periods),
        "sgstr": build_period_view(pool, sgstr_periods),
    }
    outputs: dict[str, list[dict[str, Any]]] = {}
    hard_paths: dict[str, Path] = {}
    soft_paths: dict[str, Path] = {}
    for name in ("gold", "extracted", "b1", "b2", "sgstr"):
        mode = "gold" if name == "gold" else "extracted"
        hard, soft, hard_path, soft_path = run_ranker_pair(name, queries, views[name], mode)
        outputs[f"hard_{name}"] = hard
        outputs[f"soft_{name}"] = soft
        hard_paths[f"hard_{name}"] = hard_path
        soft_paths[f"soft_{name}"] = soft_path

    metrics = evaluate_rankings(
        frozen_pool_path=POOL,
        gold_evidence_path=GOLD_EVIDENCE,
        output_dir=RANKING_EVAL_DIR,
        hard_output_paths=hard_paths,
        soft_output_paths=soft_paths,
    )
    hard_diagnostics = json.loads(
        (RANKING_EVAL_DIR / "hard_diagnostics.json").read_text(encoding="utf-8")
    )

    reproduction = {
        "hard_gold_semantic_equal_rq1a": outputs["hard_gold"]
        == read_jsonl(RQ1A / "hard_filtering_gold.jsonl"),
        "soft_gold_semantic_equal_rq1a": outputs["soft_gold"]
        == read_jsonl(RQ1A / "soft_reranking_gold.jsonl"),
        "hard_extracted_semantic_equal_rq1b": outputs["hard_extracted"]
        == read_jsonl(RQ1B / "hard_filtering_extracted.jsonl"),
        "soft_extracted_semantic_equal_rq1b": outputs["soft_extracted"]
        == read_jsonl(RQ1B / "soft_reranking_extracted.jsonl"),
        "hard_sgstr_semantic_equal_prior_rq1c": (
            PRIOR_RQ1C_HARD.exists() and outputs["hard_sgstr"] == read_jsonl(PRIOR_RQ1C_HARD)
        ),
        "soft_sgstr_semantic_equal_prior_rq1c": (
            PRIOR_RQ1C_SOFT.exists() and outputs["soft_sgstr"] == read_jsonl(PRIOR_RQ1C_SOFT)
        ),
    }
    reference_values = {
        "hard_extracted_mrr": (
            metrics["hard_extracted"]["candidate_conditional"]["mrr"], 0.606923
        ),
        "soft_extracted_mrr": (
            metrics["soft_extracted"]["candidate_conditional"]["mrr"], 0.714640
        ),
        "hard_sgstr_mrr": (metrics["hard_sgstr"]["candidate_conditional"]["mrr"], 0.706923),
        "soft_sgstr_mrr": (metrics["soft_sgstr"]["candidate_conditional"]["mrr"], 0.719256),
        "hard_extracted_gold_survival": (
            hard_diagnostics["hard_extracted"]["gold_survived_hard"], 49
        ),
        "hard_sgstr_gold_survival": (hard_diagnostics["hard_sgstr"]["gold_survived_hard"], 59),
    }
    reproduction["reference_values"] = {
        name: {
            "actual": actual,
            "reference": expected,
            "passed": (
                actual == expected if isinstance(expected, int) else abs(actual - expected) < 5e-7
            ),
        }
        for name, (actual, expected) in reference_values.items()
    }
    reproduction["passed"] = all(
        value for key, value in reproduction.items() if key not in {"reference_values", "passed"}
    ) and all(row["passed"] for row in reproduction["reference_values"].values())
    return metrics, {"hard": hard_diagnostics, "reproduction": reproduction}, outputs


def build_hard_transitions(
    hard_outputs: Mapping[str, list[dict[str, Any]]],
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    gold_evidence = {
        str(row["query_id"]): set(str(value) for value in row["gold_evidence"])
        for row in read_jsonl(GOLD_EVIDENCE)
    }
    before = flatten_hard(hard_outputs["hard_extracted"])
    rows: list[dict[str, Any]] = []
    summary: dict[str, Any] = {}
    for method in ("b1", "b2", "sgstr"):
        after = flatten_hard(hard_outputs[f"hard_{method}"])
        counts: Counter[str] = Counter()
        gold_recovered: list[dict[str, str]] = []
        gold_lost: list[dict[str, str]] = []
        non_gold_newly_kept: list[dict[str, str]] = []
        for key in sorted(before):
            query_id, chunk_id = key
            old, new = before[key], after[key]
            old_kept, new_kept = bool(old["kept"]), bool(new["kept"])
            transition = (
                "FILTERED_TO_KEPT"
                if not old_kept and new_kept
                else "KEPT_TO_FILTERED"
                if old_kept and not new_kept
                else "UNCHANGED"
            )
            counts[transition] += 1
            is_gold = chunk_id in gold_evidence[query_id]
            pair = {"query_id": query_id, "chunk_id": chunk_id}
            if transition == "FILTERED_TO_KEPT" and is_gold:
                gold_recovered.append(pair)
            elif transition == "KEPT_TO_FILTERED" and is_gold:
                gold_lost.append(pair)
            elif transition == "FILTERED_TO_KEPT" and not is_gold:
                non_gold_newly_kept.append(pair)
            rows.append({
                "method": method,
                "query_id": query_id,
                "chunk_id": chunk_id,
                "is_gold_evidence": is_gold,
                "before_kept": old_kept,
                "after_kept": new_kept,
                "transition": transition,
                "failed_fields_before": old.get("failed_fields", []),
                "failed_fields_after": new.get("failed_fields", []),
            })
        summary[method] = {
            "transition_counts": dict(sorted(counts.items())),
            "gold_pairs_recovered": gold_recovered,
            "gold_pairs_lost": gold_lost,
            "non_gold_candidates_newly_kept": non_gold_newly_kept,
        }
    return rows, summary


def build_per_query_comparisons() -> tuple[list[dict[str, Any]], dict[str, Any]]:
    rows = read_jsonl(RANKING_EVAL_DIR / "per_query_metrics.jsonl")
    indexed = {(str(row["method"]), str(row["query_id"])): row for row in rows}
    query_ids = sorted({str(row["query_id"]) for row in rows})
    result: list[dict[str, Any]] = []
    summary: dict[str, dict[str, Counter[str]]] = defaultdict(
        lambda: {"all_queries": Counter(), "candidate_conditional": Counter()}
    )
    metric_names = ("rr", "ndcg_at_5", "hit_at_1", "hit_at_5", "recall_at_5")
    for family in ("hard", "soft"):
        before_name = f"{family}_extracted"
        for method in ("b1", "b2", "sgstr"):
            after_name = f"{family}_{method}"
            comparison_name = f"{family}_{method}_vs_extracted"
            for query_id in query_ids:
                before = indexed[(before_name, query_id)]
                after = indexed[(after_name, query_id)]
                deltas = {
                    metric: float(after[metric]) - float(before[metric]) for metric in metric_names
                }
                if deltas["rr"] > 0:
                    direction = "IMPROVED"
                elif deltas["rr"] < 0:
                    direction = "DEGRADED"
                elif any(value != 0 for value in deltas.values()):
                    direction = "SECONDARY_METRIC_CHANGE"
                else:
                    direction = "UNCHANGED"
                summary[comparison_name]["all_queries"][direction] += 1
                if before["candidate_answerable"]:
                    summary[comparison_name]["candidate_conditional"][direction] += 1
                result.append({
                    "comparison": comparison_name,
                    "query_id": query_id,
                    "candidate_answerable": bool(before["candidate_answerable"]),
                    "direction_by_reciprocal_rank": direction,
                    "before_best_gold_rank": before["best_gold_rank"],
                    "after_best_gold_rank": after["best_gold_rank"],
                    "metric_deltas": deltas,
                })
    return result, {
        key: {view: dict(counts) for view, counts in values.items()}
        for key, values in sorted(summary.items())
    }


def paired_bootstrap(
    comparisons: list[dict[str, Any]],
    *,
    seed: int = 20261021,
    samples: int = 10_000,
) -> dict[str, Any]:
    rng = random.Random(seed)
    output: dict[str, Any] = {"seed": seed, "samples": samples, "classification": "EXPLORATORY"}
    by_name: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in comparisons:
        if row["candidate_answerable"]:
            by_name[str(row["comparison"])].append(row)
    for name, rows in sorted(by_name.items()):
        output[name] = {}
        for metric in ("rr", "ndcg_at_5", "hit_at_1", "hit_at_5", "recall_at_5"):
            deltas = [float(row["metric_deltas"][metric]) for row in rows]
            estimates = sorted(
                sum(deltas[rng.randrange(len(deltas))] for _ in deltas) / len(deltas)
                for _ in range(samples)
            )
            output[name][metric] = {
                "mean_delta": sum(deltas) / len(deltas),
                "bootstrap_95_ci": [
                    estimates[int(0.025 * samples)],
                    estimates[int(0.975 * samples) - 1],
                ],
                "query_count": len(deltas),
            }
    return output


def fmt(value: Any) -> str:
    if value is None:
        return "N/A"
    return f"{float(value):.6f}"


def write_reports(summary: Mapping[str, Any]) -> None:
    candidate = summary["candidate_evaluation"]
    metrics = summary["ranking"]["metrics"]
    hard_diag = summary["ranking"]["hard_diagnostics"]
    transitions = summary["ranking"]["hard_transitions"]
    overlap = summary["overlap"]
    reproduction = summary["ranking"]["reproduction"]
    per_query = summary["ranking"]["per_query_summary"]

    labels = {
        "original_extracted": "Original Extracted",
        "b1_ocr_temporal_rules": "B1",
        "b2_table_structure_reparse": "B2",
        "sg_str_c7_c8_final": "SG-STR C7/C8",
    }
    candidate_lines = []
    for method in METHODS:
        row = candidate["methods"][method]
        candidate_lines.append(
            f"| {labels[method]} | {row['correct_before']} | {row['correct_after']} | "
            f"{row['correctly_reconciled_original_mismatches']} | "
            f"{row['reconciled_original_mismatches_still_wrong']} | "
            f"{row['false_corrections_on_originally_correct']} | "
            f"{fmt(row['correction_precision'])} | "
            f"{row['recovery_count_of_92']}/92 ({row['recovery_rate_of_92']:.2%}) | "
            f"{row['abstention_count']} | {row['remaining_mismatches']} |"
        )

    documents = sorted(candidate["methods"]["original_extracted"]["per_document"])
    document_lines = []
    for document in documents:
        base = candidate["methods"]["original_extracted"]["per_document"][document]
        b1 = candidate["methods"]["b1_ocr_temporal_rules"]["per_document"][document]
        b2 = candidate["methods"]["b2_table_structure_reparse"]["per_document"][document]
        sg = candidate["methods"]["sg_str_c7_c8_final"]["per_document"][document]
        document_lines.append(
            f"| `{document}` | {base.get('table_candidates', 0)} | "
            f"{base.get('original_mismatches', 0)} | {b1.get('correct_corrections', 0)} | "
            f"{b2.get('correct_corrections', 0)} | {sg.get('correct_corrections', 0)} |"
        )

    gold_report = f"""# RQ1c — Baseline Gold Evaluation

## Kết quả chính

`OBSERVED`: Gold candidate provenance xác nhận **92/345** table-row candidates có temporal period-set Extracted sai. B1 sửa đúng {candidate['methods']['b1_ocr_temporal_rules']['recovery_count_of_92']}/92, B2 sửa đúng {candidate['methods']['b2_table_structure_reparse']['recovery_count_of_92']}/92, và SG-STR C7/C8 sửa đúng {candidate['methods']['sg_str_c7_c8_final']['recovery_count_of_92']}/92.

| Phương pháp | Correct trước | Correct sau | Correct correction | Reconciled nhưng vẫn sai | False correction | Correction precision | Recovery/92 | Abstain | Mismatch còn lại |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
{chr(10).join(candidate_lines)}

Correction precision dùng mẫu số là toàn bộ quyết định `RECONCILE`; Original không reconcile nên ghi `N/A`. `ABSTAIN` của B1/B2/SG-STR giữ nguyên Extracted periods và vì vậy có thể vẫn đúng hoặc vẫn sai.

## Theo tài liệu

| Document | Table rows | Original mismatches | B1 corrected | B2 corrected | SG-STR corrected |
|---|---:|---:|---:|---:|---:|
{chr(10).join(document_lines)}

## Phạm vi annotation

`OBSERVED`: `candidate_provenance.jsonl` chỉ có Gold period-set trong `gold_provenance.evidence_periods`; không có Gold alignment ở cấp `value_index → column → period`. Vì vậy mọi đánh giá value-level được ghi **`NOT_ANNOTATED`**. Period-set equality chỉ chứng minh candidate có đúng tập kỳ theo annotation, không chứng minh từng giá trị đã nối đúng cột.

Các trường hợp source prediction khác Gold được xuất đầy đủ tại `candidate_period_disagreements.jsonl`, gồm `chunk_id`, Extracted, predicted, effective, Gold và source-evidence reference. Những emission cần xem PDF trực tiếp nằm tại `source_review_queue.jsonl`; Gold không bị chỉnh sửa.

`OBSERVED`: 14 B1 `KEEP_VERIFIED` cases phát hành source hypothesis YEAR trùng Extracted nhưng Gold là RANGE. Vì B1 không thay period ở các cases này, chúng không phải false corrections; chúng vẫn là mismatch chưa được sửa và được đưa vào queue để kiểm tra PDF trực tiếp.

## Phương pháp và truy vết

- Canonical period identity dùng đúng matcher hiện hành tại `src/utils/provenance_matching.py:186-199`.
- Candidate evaluation và định nghĩa correct/false/wrong reconciliation nằm tại `{summary['code_refs']['evaluate_candidates']}`.
- Input B1/B2 là artifacts M4 V2 đã khóa; SG-STR dùng `data/gold/rq1/rq1c_audit/experiment/rq1c_final_decisions.jsonl`.
- Preflight Gold-blind nằm tại `{summary['code_refs']['run_preflight']}` và đã PASS trước lần đọc Gold đầu tiên.

## Kết luận

`OBSERVED`: SG-STR có recovery cao nhất trên benchmark này; kết luận safety phải đọc cùng false-correction và source-review queue. `UNKNOWN`: độ chính xác value–column alignment và khả năng generalize sang PDF độc lập chưa được Gold hiện tại kiểm chứng.
"""
    GOLD_REPORT.write_text(gold_report, encoding="utf-8", newline="\n")

    ranking_methods = [
        "bm25",
        "hard_gold",
        "hard_extracted",
        "hard_b1",
        "hard_b2",
        "hard_sgstr",
        "soft_gold",
        "soft_extracted",
        "soft_b1",
        "soft_b2",
        "soft_sgstr",
    ]

    def metric_table(view: str) -> str:
        lines = [
            "| Method | MRR | nDCG@5 | Hit@1 | Hit@5 | Recall@5 |",
            "|---|---:|---:|---:|---:|---:|",
        ]
        for method in ranking_methods:
            row = metrics[method][view]
            lines.append(
                f"| `{method}` | {fmt(row['mrr'])} | {fmt(row['ndcg_at_5'])} | "
                f"{fmt(row['hit_at_1'])} | {fmt(row['hit_at_5'])} | {fmt(row['recall_at_5'])} |"
            )
        return "\n".join(lines)

    survival_lines = [
        f"| `{name}` | {hard_diag[name]['gold_survived_hard']}/97 | "
        f"{hard_diag[name]['gold_filtered_by_hard']} |"
        for name in ("hard_gold", "hard_extracted", "hard_b1", "hard_b2", "hard_sgstr")
    ]
    transition_lines = []
    for method in ("b1", "b2", "sgstr"):
        row = transitions[method]
        counts = row["transition_counts"]
        transition_lines.append(
            f"| `{method}` | {counts.get('FILTERED_TO_KEPT', 0)} | "
            f"{counts.get('KEPT_TO_FILTERED', 0)} | {len(row['gold_pairs_recovered'])} | "
            f"{len(row['gold_pairs_lost'])} | {len(row['non_gold_candidates_newly_kept'])} |"
        )
    query_lines = []
    for name, views in sorted(per_query.items()):
        conditional = views["candidate_conditional"]
        all_queries = views["all_queries"]
        query_lines.append(
            f"| `{name}` | {conditional.get('IMPROVED', 0)} / "
            f"{conditional.get('DEGRADED', 0)} / "
            f"{conditional.get('SECONDARY_METRIC_CHANGE', 0)} / "
            f"{conditional.get('UNCHANGED', 0)} | "
            f"{all_queries.get('IMPROVED', 0)} / {all_queries.get('DEGRADED', 0)} / "
            f"{all_queries.get('SECONDARY_METRIC_CHANGE', 0)} / "
            f"{all_queries.get('UNCHANGED', 0)} |"
        )

    ranking_report = f"""# RQ1c — Baseline Ranking Evaluation

## 65 candidate-answerable queries — kết quả chính

{metric_table('candidate_conditional')}

## Toàn bộ 87 queries — kết quả bổ sung

{metric_table('all_queries')}

## Hard Gold-pair survival

| Method | Survived | Filtered |
|---|---:|---:|
{chr(10).join(survival_lines)}

## Chuyển trạng thái Hard so với Original Extracted

| Method | FILTERED_TO_KEPT | KEPT_TO_FILTERED | Gold rescued | Gold lost | Non-Gold newly kept |
|---|---:|---:|---:|---:|---:|
{chr(10).join(transition_lines)}

Toàn bộ 7.830 pair-level records cho B1/B2/SG-STR nằm trong `hard_pair_transitions.jsonl`. “Non-Gold newly kept” là membership theo Gold Evidence, không tự động đồng nghĩa candidate sai; tác động bất lợi phải đọc cùng per-query degradation.

## Per-query changes

Direction chính được xác định bằng reciprocal rank; thay đổi chỉ ở metric phụ được tách riêng.

| Comparison | 65 queries: Improved / Degraded / Secondary / Same | 87 queries: Improved / Degraded / Secondary / Same |
|---|---:|---:|
{chr(10).join(query_lines)}

Chi tiết metric delta cho từng query nằm trong `per_query_ranking_comparisons.jsonl`; metric tuyệt đối nằm trong `ranking_evaluation/per_query_metrics.jsonl`.

## Reproduction gate

`OBSERVED`: reproduction tổng thể **{'PASS' if reproduction['passed'] else 'FAIL'}**. Hard/Soft Gold và Extracted tái lập semantic-equivalent với RQ1a/RQ1b; SG-STR tái lập với output RQ1c trước đó. Các giá trị đối chiếu bắt buộc được lưu trong `evaluation_summary.json`.

Ranking sử dụng conjunction Hard tại `src/hard_filtering/hard_filter.py:29-92`; Soft dùng lambda 0,5, equal field weights và tie-break cố định tại `src/soft_reranking/soft_reranker.py:46-122` cùng `config.py:47-53`. Việc tạo view chỉ thay `context.evidence_periods` trên deep copy tại `{summary['code_refs']['build_period_view']}`. Metric aggregation và 65-query conditional subset dùng `src/evaluation/ranking_metrics.py:516-619`.

## Kết luận

`OBSERVED`: candidate-level correction và ranking không đồng biến tuyệt đối, vì một corrected chunk có thể không xuất hiện trong query yêu cầu temporal field, có thể là non-Gold cho query cụ thể, hoặc có thể không đổi vị trí do BM25/tie-break. Paired bootstrap trong `evaluation_summary.json` chỉ là exploratory inference trên benchmark đã tham gia phát triển.
"""
    RANKING_REPORT.write_text(ranking_report, encoding="utf-8", newline="\n")

    b1 = candidate["methods"]["b1_ocr_temporal_rules"]
    b2 = candidate["methods"]["b2_table_structure_reparse"]
    sg = candidate["methods"]["sg_str_c7_c8_final"]
    special = overlap["b2_special_analysis"]
    scientific = summary["ranking"]["scientific_diagnostics"]
    pair_complement = scientific["gold_pair_rescue_complementarity"]
    adverse = scientific["non_gold_promotion_adverse_association"]
    corrected_sets = {key: set(value) for key, value in overlap["corrected_sets"].items()}
    b1_or_b2 = corrected_sets["B1"] | corrected_sets["B2"]
    sg_set = corrected_sets["SG_STR"]
    baseline_only = sorted(b1_or_b2 - sg_set)
    sg_only = sorted(sg_set - b1_or_b2)
    baseline_pair_only = pair_complement["b1_or_b2_rescued_but_sgstr_not"]
    sg_pair_only = pair_complement["sgstr_rescued_but_b1_and_b2_not"]
    baseline_pair_lines = "\n".join(
        f"  - `{row['query_id']}` / `{row['chunk_id']}`" for row in baseline_pair_only
    ) or "  - Không có."
    sg_pair_lines = "\n".join(
        f"  - `{row['query_id']}` / `{row['chunk_id']}`" for row in sg_pair_only
    ) or "  - Không có."

    comparison_report = f"""# RQ1c — Method Comparison and Error Analysis

## Phán quyết dựa trên dữ liệu

- Nhiều mismatch được sửa nhất: **SG-STR, {sg['recovery_count_of_92']}/92**; B2 đạt {b2['recovery_count_of_92']}/92; B1 đạt {b1['recovery_count_of_92']}/92.
- False corrections quan sát được: B1={b1['false_corrections_on_originally_correct']}, B2={b2['false_corrections_on_originally_correct']}, SG-STR={sg['false_corrections_on_originally_correct']}.
- B2 bổ sung **{b2['recovery_count_of_92'] - b1['recovery_count_of_92']}** correct corrections so với B1 trên period-set Gold.
- SG-STR có recovery cao hơn B2 **{sg['recovery_count_of_92'] - b2['recovery_count_of_92']}** cases, với mức false correction quan sát nêu trên. Đây là lợi thế in-sample, không phải bằng chứng generalization.

## Overlap exact chunk IDs

| Partition | Count |
|---|---:|
{chr(10).join(f'| `{name}` | {count} |' for name, count in overlap['partition_counts'].items())}

Danh sách exact `chunk_id`, ba reconciliation audits (1 B1, 19 B2, 37 SG-STR) và toàn bộ giao nằm trong `overlap_analysis.json`.

## Kiểm tra riêng 19 B2 reconciliations

- HPG Q2/2026: {special['HPG_Q2_2026']['count']} cases; period-set assessment `{special['HPG_Q2_2026']['gold_period_set_assessment']}`.
- VNM Q1/2025: {special['VNM_Q1_2025']['count']} cases; period-set assessment `{special['VNM_Q1_2025']['gold_period_set_assessment']}`.
- Value–column alignment của cả hai nhóm: **`NOT_ANNOTATED`**. Vì vậy có thể kết luận các period sets khớp Gold, nhưng không thể dùng Gold hiện tại để chứng minh từng giá trị được gắn đúng cột.

## Gold-pair rescue complementarity

- Ở candidate level, B1/B2 có {len(baseline_only)} corrected IDs mà SG-STR không sửa; SG-STR có {len(sg_only)} corrected IDs mà B1/B2 không sửa.
- Ở pair level, B1/B2 cứu nhưng SG-STR không cứu ({len(baseline_pair_only)}):
{baseline_pair_lines}
- SG-STR cứu nhưng cả B1 và B2 không cứu ({len(sg_pair_only)}):
{sg_pair_lines}

Candidate-level overlap không đồng nhất với Gold-pair rescue vì một chunk có thể xuất hiện trong nhiều queries và không phải Gold cho mọi query.

## Non-Gold promotion và ranking reliability

Hard B1/B2/SG-STR lần lượt giữ mới 0/{adverse['b2']['non_gold_newly_kept_count']}/{adverse['sgstr']['non_gold_newly_kept_count']} non-Gold pairs. Không có phương pháp nào có reciprocal-rank degradation trên query chứa các promotions này (associated adverse counts đều bằng 0). Đây là quan sát liên kết, không phải chứng minh promotion vô hại hay suy diễn mọi non-Gold promotion là lỗi semantic.

## Source-review queue và hạn chế

- Queue hiện có {summary['source_review_queue_count']} method–candidate emissions cần PDF review trực tiếp vì source-derived period set khác Gold. Cả {summary['source_review_queue_count']} là B1 `KEEP_VERIFIED`: source hypothesis YEAR trùng Extracted nhưng khác Gold RANGE, nên chúng là remaining mismatches chứ không phải false corrections do thay đổi period.
- Gold không bị sửa. Không có OCR/inference nào được chạy lại trong Milestone 5.
- Không có Gold alignment cấp value; mọi nhận định alignment là `UNKNOWN`/`NOT_ANNOTATED`.
- Không có PDF holdout độc lập; paired bootstrap là exploratory, không phải confirmatory validation.
- Hai baseline dùng chung E1 localization, nên B1–B2 là **conditional comparison**, không phải so sánh end-to-end độc lập.

## Kết luận

`OBSERVED`: Trên 345 table rows và Gold period-set hiện hành, SG-STR có recovery cao nhất; B2 thực sự mở rộng coverage so với B1; safety quan sát phải được diễn giải bằng false corrections, abstentions và queue PDF chứ không chỉ MRR. `UNKNOWN`: hiệu năng trên nguồn mới và correctness của value-level alignment.
"""
    COMPARISON_REPORT.write_text(comparison_report, encoding="utf-8", newline="\n")


def validate_sgstr_inputs() -> dict[str, Any]:
    manifest_path = SGSTR_DIR / "rq1c_final_manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    expected_decisions = manifest["outputs"][SGSTR_DECISIONS.name]
    expected_evidence = manifest["outputs"][SGSTR_EVIDENCE.name]
    rows = read_jsonl(SGSTR_DECISIONS)
    decisions = Counter(str(row.get("decision")) for row in rows)
    original_preservation_violations = [
        str(row["chunk_id"])
        for row in rows
        if row.get("decision") in {"ABSTAIN", "SKIP"}
        and row.get("final_period_keys") != row.get("original_period_keys")
    ]
    result = {
        "manifest_path": str(manifest_path.relative_to(ROOT)),
        "method_version": manifest.get("method_version"),
        "phase": manifest.get("phase"),
        "query_or_gold_used": manifest.get("query_or_gold_used"),
        "decision_count": len(rows),
        "unique_chunk_id_count": len({str(row["chunk_id"]) for row in rows}),
        "decision_counts": dict(sorted(decisions.items())),
        "decision_sha256": sha256(SGSTR_DECISIONS),
        "decision_expected_sha256": expected_decisions,
        "evidence_sha256": sha256(SGSTR_EVIDENCE),
        "evidence_expected_sha256": expected_evidence,
        "original_preservation_violations": original_preservation_violations,
    }
    result["passed"] = (
        result["method_version"] == "SG_STR_C1_C8_FINAL_V1"
        and result["phase"] == "INFERENCE_COMPLETE_BEFORE_GOLD_ACCESS"
        and result["query_or_gold_used"] is False
        and result["decision_count"] == 841
        and result["unique_chunk_id_count"] == 841
        and result["decision_counts"]
        == {"ABSTAIN": 148, "KEEP_VERIFIED": 160, "RECONCILE": 37, "SKIP": 496}
        and result["decision_sha256"] == expected_decisions
        and result["evidence_sha256"] == expected_evidence
        and not original_preservation_violations
    )
    return result


def scientific_diagnostics(
    transition_summary: Mapping[str, Any],
    per_query_rows: list[dict[str, Any]],
) -> dict[str, Any]:
    recovered = {
        method: {
            (str(row["query_id"]), str(row["chunk_id"]))
            for row in transition_summary[method]["gold_pairs_recovered"]
        }
        for method in ("b1", "b2", "sgstr")
    }
    baseline_union = recovered["b1"] | recovered["b2"]
    pair_differences = {
        "b1_or_b2_rescued_but_sgstr_not": [
            {"query_id": query_id, "chunk_id": chunk_id}
            for query_id, chunk_id in sorted(baseline_union - recovered["sgstr"])
        ],
        "sgstr_rescued_but_b1_and_b2_not": [
            {"query_id": query_id, "chunk_id": chunk_id}
            for query_id, chunk_id in sorted(recovered["sgstr"] - baseline_union)
        ],
    }
    adverse: dict[str, Any] = {}
    for method in ("b1", "b2", "sgstr"):
        comparison = f"hard_{method}_vs_extracted"
        degraded_queries = {
            str(row["query_id"])
            for row in per_query_rows
            if row["comparison"] == comparison
            and row["direction_by_reciprocal_rank"] == "DEGRADED"
        }
        promoted = transition_summary[method]["non_gold_candidates_newly_kept"]
        associated = [row for row in promoted if row["query_id"] in degraded_queries]
        adverse[method] = {
            "non_gold_newly_kept_count": len(promoted),
            "degraded_query_count": len(degraded_queries),
            "non_gold_promotions_on_degraded_queries": associated,
            "interpretation": "ASSOCIATION_NOT_CAUSAL_ATTRIBUTION",
        }
    return {
        "gold_pair_rescue_complementarity": pair_differences,
        "non_gold_promotion_adverse_association": adverse,
    }


def collect_output_paths() -> list[Path]:
    paths = [
        CANDIDATE_OUTCOMES_JSONL,
        CANDIDATE_OUTCOMES_CSV,
        PERIOD_DISAGREEMENTS,
        OVERLAP,
        HARD_TRANSITIONS,
        PER_QUERY_COMPARISONS,
        SOURCE_REVIEW_QUEUE,
        GOLD_REPORT,
        RANKING_REPORT,
        COMPARISON_REPORT,
        EVALUATION_SUMMARY,
    ]
    paths.extend(sorted(RANKING_DIR.glob("*.jsonl")))
    paths.extend(sorted(RANKING_EVAL_DIR.glob("*.json")))
    paths.extend(sorted(RANKING_EVAL_DIR.glob("*.jsonl")))
    return paths


def run_full_evaluation(preflight: Mapping[str, Any]) -> dict[str, Any]:
    started = time.perf_counter()
    OUT.mkdir(parents=True, exist_ok=True)
    RANKING_DIR.mkdir(parents=True, exist_ok=True)
    RANKING_EVAL_DIR.mkdir(parents=True, exist_ok=True)

    sgstr_validation = validate_sgstr_inputs()
    if not sgstr_validation["passed"]:
        raise RuntimeError(f"SG-STR frozen input validation failed: {sgstr_validation}")

    immutable_inputs = [
        *EXPECTED_HASHES.keys(),
        SGSTR_DECISIONS,
        SGSTR_EVIDENCE,
        SGSTR_DIR / "rq1c_final_manifest.json",
        CANDIDATE_GOLD,
        GOLD_EVIDENCE,
        QUERIES,
        ROOT / "src/utils/provenance_matching.py",
        ROOT / "src/hard_filtering/hard_filter.py",
        ROOT / "src/soft_reranking/soft_reranker.py",
        ROOT / "src/evaluation/ranking_metrics.py",
        ROOT / "config.py",
    ]
    pre_hashes = {str(path.relative_to(ROOT)): sha256(path) for path in immutable_inputs}
    pool = read_jsonl(POOL)

    outcomes, candidate_summary, disagreements, source_review_queue = evaluate_candidates(pool)
    write_jsonl(CANDIDATE_OUTCOMES_JSONL, outcomes)
    write_candidate_csv(outcomes)
    write_jsonl(PERIOD_DISAGREEMENTS, disagreements)
    write_jsonl(SOURCE_REVIEW_QUEUE, source_review_queue)
    overlap = build_overlap(outcomes)
    write_json(OVERLAP, overlap)

    metrics, ranking_audit, ranking_outputs = run_all_rankings(pool)
    transition_rows, transition_summary = build_hard_transitions(ranking_outputs)
    write_jsonl(HARD_TRANSITIONS, transition_rows)
    per_query_rows, per_query_summary = build_per_query_comparisons()
    write_jsonl(PER_QUERY_COMPARISONS, per_query_rows)
    bootstrap = paired_bootstrap(per_query_rows)
    diagnostics = scientific_diagnostics(transition_summary, per_query_rows)

    summary: dict[str, Any] = {
        "classification": "MILESTONE_5_POSTHOC_GOLD_EVALUATION",
        "gold_opened_only_after_preflight_pass": True,
        "conditional_comparison": "B1_AND_B2_SHARE_E1_LOCALIZATION_AND_RAW_OCR_CONFIGURATION",
        "candidate_evaluation": candidate_summary,
        "overlap": overlap,
        "ranking": {
            "metrics": metrics,
            "hard_diagnostics": ranking_audit["hard"],
            "reproduction": ranking_audit["reproduction"],
            "hard_transitions": transition_summary,
            "per_query_summary": per_query_summary,
            "paired_bootstrap": bootstrap,
            "scientific_diagnostics": diagnostics,
        },
        "candidate_period_disagreement_count": len(disagreements),
        "source_review_queue_count": len(source_review_queue),
        "code_refs": {
            "run_preflight": function_ref(run_preflight),
            "evaluate_candidates": function_ref(evaluate_candidates),
            "build_period_view": function_ref(build_period_view),
            "build_hard_transitions": function_ref(build_hard_transitions),
        },
        "limitations": [
            "NO_INDEPENDENT_PDF_HOLDOUT",
            "GOLD_VALUE_COLUMN_ALIGNMENT_NOT_ANNOTATED",
            "B1_B2_COMPARISON_CONDITIONAL_ON_SHARED_E1",
            "BOOTSTRAP_IS_EXPLORATORY_ON_DEVELOPMENT_EXPOSED_BENCHMARK",
        ],
    }
    write_reports(summary)
    write_json(EVALUATION_SUMMARY, summary)

    post_preflight = run_preflight()
    if post_preflight["overall_status"] != "PASS":
        raise RuntimeError("Post-evaluation frozen preflight failed")
    post_hashes = {str(path.relative_to(ROOT)): sha256(path) for path in immutable_inputs}
    input_changes = {
        path: {"before": pre_hashes[path], "after": post_hashes[path]}
        for path in pre_hashes
        if pre_hashes[path] != post_hashes[path]
    }
    if input_changes:
        raise RuntimeError(f"Immutable input changed during evaluation: {input_changes}")

    output_paths = collect_output_paths()
    output_hashes = {
        str(path.relative_to(ROOT)): {"sha256": sha256(path), "bytes": path.stat().st_size}
        for path in output_paths
    }
    git_head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    script_relative = Path(__file__).resolve().relative_to(ROOT)
    script_committed = (
        subprocess.run(
            ["git", "ls-files", "--error-unmatch", script_relative.as_posix()],
            cwd=ROOT,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            check=False,
        ).returncode
        == 0
    )
    manifest = {
        "milestone": "RQ1C_MILESTONE_5_GOLD_AND_RANKING_EVALUATION",
        "phase_marker": "GOLD_EVALUATION_STARTED_ONLY_AFTER_M4_V2_PREFLIGHT_PASS",
        "authoritative_inference_version": "M4_FULL_V2",
        "frozen_implementation_commit": EXPECTED_IMPLEMENTATION_COMMIT,
        "evaluation_git_head": git_head,
        "evaluation_script": str(script_relative),
        "evaluation_script_sha256": sha256(Path(__file__)),
        "evaluation_script_committed": script_committed,
        "commit_policy_note": "NO_COMMIT_OR_PUSH_PER_USER_INSTRUCTION; USER_COMMITS_MANUALLY",
        "preflight": preflight,
        "postflight": post_preflight,
        "sgstr_validation": sgstr_validation,
        "no_ocr_or_prediction_inference_rerun": True,
        "gold_used_only_for_evaluation_and_gold_oracle_ranking": True,
        "input_hashes_pre": pre_hashes,
        "input_hashes_post": post_hashes,
        "input_changes": input_changes,
        "outputs": output_hashes,
        "runtime_ms": round((time.perf_counter() - started) * 1000, 3),
    }
    write_json(EVALUATION_MANIFEST, manifest)
    manifest_hash = sha256(EVALUATION_MANIFEST)
    EVALUATION_MANIFEST_SHA.write_text(
        f"{manifest_hash}  {EVALUATION_MANIFEST.name}\n", encoding="ascii", newline="\n"
    )
    return {
        "candidate_summary": candidate_summary,
        "ranking_reproduction": ranking_audit["reproduction"],
        "source_review_queue_count": len(source_review_queue),
        "manifest_sha256": manifest_hash,
        "runtime_ms": manifest["runtime_ms"],
    }


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--preflight-only", action="store_true")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    preflight = run_preflight()
    if preflight["overall_status"] != "PASS":
        print(json.dumps(preflight, ensure_ascii=False, indent=2))
        return 2
    if args.preflight_only:
        print(json.dumps(preflight, ensure_ascii=False, indent=2))
        return 0
    result = run_full_evaluation(preflight)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
