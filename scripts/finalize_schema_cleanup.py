"""Final one-time cleanup of persisted chunk/candidate quality scores.

The removed fields were parsing-time diagnostics and are not inputs to BM25,
Hard/Soft, SG-STR, RQ2 annotation, or the RQ2 evaluators.  The migration keeps
exact pre-cleanup copies and verifies that every non-removed field is unchanged.
"""

from __future__ import annotations

import hashlib
import json
import shutil
from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
MIGRATION_ROOT = ROOT / "data/migrations/final_schema_cleanup_20261102"
BACKUP_ROOT = MIGRATION_ROOT / "pre_cleanup"

REMOVED_CONTEXT_FIELDS = (
    "layout_confidence",
    "geometry_confidence",
    "structure_confidence",
    "geometry_score",
    "structure_score",
    "table_quality_score",
)

DATA_TARGETS = {
    "data/chunks/chunks.jsonl": "spaced",
    "data/corpus_versions/final_corpus_v1/chunks.jsonl": "spaced",
    "data/output/rq1/shared/v2/query_candidates_v2.jsonl": "compact",
    "data/output/rq1/shared/unique_candidates_for_provenance.jsonl": "spaced",
    "data/gold/rq1/candidate_provenance.jsonl": "spaced",
}

CONTROL_TARGETS = (
    "data/corpus_versions/final_corpus_v1/manifest.json",
    "data/output/rq1/shared/v2/query_candidates_v2.lock.json",
    "data/gold/rq2/manifest.json",
)

EXPECTED_PRE_HASHES = {
    "data/chunks/chunks.jsonl": "9790df4a6d13c5737c37d635cc90dd882c3c7fd6ee4e064719225051e2594e26",
    "data/corpus_versions/final_corpus_v1/chunks.jsonl": "9790df4a6d13c5737c37d635cc90dd882c3c7fd6ee4e064719225051e2594e26",
    "data/output/rq1/shared/v2/query_candidates_v2.jsonl": "52aac0c1591f3aaec1f3d5c36f58bac4158016791a1020f40198d0ff7076548f",
    "data/output/rq1/shared/v2/query_candidates_v2.lock.json": "3c7d59e28443fa1f20cfd6f9a4ed6f216c736146e333970ca9faf035cfba61be",
    "data/output/rq1/shared/unique_candidates_for_provenance.jsonl": "d42caf32d64568301aaf3766329a5f599a5e5fb882aca88e1c0764434eeb1cda",
    "data/gold/rq1/candidate_provenance.jsonl": "772a8449450307dfb64cafeb75f1638688a52ce889aeb34d2b8ddb7ef6156085",
}


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    with path.open("r", encoding="utf-8-sig") as stream:
        for line_number, line in enumerate(stream, 1):
            if line.strip():
                value = json.loads(line)
                if not isinstance(value, dict):
                    raise ValueError(f"{path}:{line_number} is not a JSON object")
                records.append(value)
    return records


def write_jsonl(path: Path, records: list[dict[str, Any]], style: str) -> None:
    separators = (",", ":") if style == "compact" else None
    temporary = path.with_suffix(path.suffix + ".schema-clean.tmp")
    with temporary.open("w", encoding="utf-8", newline="\n") as stream:
        for record in records:
            stream.write(json.dumps(record, ensure_ascii=False, separators=separators))
            stream.write("\n")
    temporary.replace(path)


def write_json(path: Path, value: dict[str, Any]) -> None:
    temporary = path.with_suffix(path.suffix + ".schema-clean.tmp")
    with temporary.open("w", encoding="utf-8", newline="\n") as stream:
        stream.write(json.dumps(value, ensure_ascii=False, indent=2) + "\n")
    temporary.replace(path)


def remove_from_context(context: Any) -> int:
    if not isinstance(context, dict):
        return 0
    removed = 0
    for field in REMOVED_CONTEXT_FIELDS:
        if field in context:
            del context[field]
            removed += 1
    return removed


def clean_record(record: dict[str, Any]) -> int:
    removed = remove_from_context(record.get("context"))
    candidates = record.get("candidates")
    if isinstance(candidates, list):
        for candidate in candidates:
            if isinstance(candidate, dict):
                removed += remove_from_context(candidate.get("context"))
    return removed


def strip_for_comparison(value: Any) -> Any:
    clone = deepcopy(value)
    if isinstance(clone, dict):
        remove_from_context(clone.get("context"))
        candidates = clone.get("candidates")
        if isinstance(candidates, list):
            for candidate in candidates:
                if isinstance(candidate, dict):
                    remove_from_context(candidate.get("context"))
    return clone


def backup(relative_path: str) -> None:
    source = ROOT / relative_path
    destination = BACKUP_ROOT / relative_path
    destination.parent.mkdir(parents=True, exist_ok=True)
    if destination.exists():
        if sha256(destination) != sha256(source):
            raise RuntimeError(f"Backup already exists with different content: {destination}")
        return
    shutil.copy2(source, destination)


def count_pool(pool: list[dict[str, Any]]) -> tuple[int, int, int]:
    query_count = len(pool)
    candidates = [candidate for query in pool for candidate in query.get("candidates", [])]
    return query_count, len(candidates), len({candidate["chunk_id"] for candidate in candidates})


def main() -> None:
    for relative_path, expected_hash in EXPECTED_PRE_HASHES.items():
        actual_hash = sha256(ROOT / relative_path)
        if actual_hash != expected_hash:
            raise RuntimeError(
                f"Pre-cleanup hash mismatch for {relative_path}: "
                f"expected {expected_hash}, got {actual_hash}"
            )

    for relative_path in (*DATA_TARGETS, *CONTROL_TARGETS):
        backup(relative_path)

    pre_hashes = {
        relative_path: sha256(ROOT / relative_path)
        for relative_path in (*DATA_TARGETS, *CONTROL_TARGETS)
    }
    removal_counts: dict[str, int] = {}
    record_counts: dict[str, int] = {}

    for relative_path, style in DATA_TARGETS.items():
        path = ROOT / relative_path
        before = read_jsonl(path)
        after = deepcopy(before)
        removed = sum(clean_record(record) for record in after)
        if [strip_for_comparison(record) for record in before] != after:
            raise RuntimeError(f"Non-target content changed in memory for {relative_path}")
        write_jsonl(path, after, style)
        readback = read_jsonl(path)
        if readback != after:
            raise RuntimeError(f"Readback mismatch for {relative_path}")
        removal_counts[relative_path] = removed
        record_counts[relative_path] = len(after)

    active_chunks_hash = sha256(ROOT / "data/chunks/chunks.jsonl")
    corpus_snapshot_hash = sha256(
        ROOT / "data/corpus_versions/final_corpus_v1/chunks.jsonl"
    )
    if active_chunks_hash != corpus_snapshot_hash:
        raise RuntimeError("Active chunks and final corpus snapshot diverged")

    pool_path = ROOT / "data/output/rq1/shared/v2/query_candidates_v2.jsonl"
    pool = read_jsonl(pool_path)
    pool_hash = sha256(pool_path)
    pool_counts = count_pool(pool)
    if pool_counts != (87, 2610, 841):
        raise RuntimeError(f"Unexpected pool counts: {pool_counts}")

    corpus_manifest_path = ROOT / "data/corpus_versions/final_corpus_v1/manifest.json"
    corpus_manifest = json.loads(corpus_manifest_path.read_text(encoding="utf-8-sig"))
    corpus_manifest["snapshot"]["chunks"]["sha256"] = corpus_snapshot_hash
    corpus_manifest["schema_cleanup"] = {
        "version": "persisted_context_v2",
        "date": "2026-11-02",
        "removed_context_fields": list(REMOVED_CONTEXT_FIELDS),
        "semantic_content_changed": False,
        "retrieval_fields_changed": False,
        "previous_chunks_sha256": EXPECTED_PRE_HASHES["data/chunks/chunks.jsonl"],
        "current_chunks_sha256": active_chunks_hash,
    }
    write_json(corpus_manifest_path, corpus_manifest)

    lock_path = ROOT / "data/output/rq1/shared/v2/query_candidates_v2.lock.json"
    lock = json.loads(lock_path.read_text(encoding="utf-8-sig"))
    lock.update(
        {
            "schema_version": "1.1",
            "benchmark_version": "rq1a_pool_v2_q070_q084_semantic_fix_schema_clean_v1",
            "migration_status": "FINAL_SCHEMA_CLEANUP_COMPLETE",
            "annotation_migrated": True,
            "benchmark_ready_for_experiments": True,
            "candidate_file": str(pool_path),
            "corpus_sha256": active_chunks_hash,
            "pool_sha256": pool_hash,
            "candidate_file_sha256": pool_hash,
            "output_sha256": pool_hash,
        }
    )
    lock["input_sha256"]["corpus"] = active_chunks_hash
    lock["schema_cleanup"] = {
        "version": "persisted_context_v2",
        "finalized_at": datetime.now(timezone.utc).isoformat(),
        "removed_context_fields": list(REMOVED_CONTEXT_FIELDS),
        "retained_ranking_fields": ["rank", "lexical_score", "base_score"],
        "previous_pool_sha256": EXPECTED_PRE_HASHES[
            "data/output/rq1/shared/v2/query_candidates_v2.jsonl"
        ],
        "previous_lock_sha256": EXPECTED_PRE_HASHES[
            "data/output/rq1/shared/v2/query_candidates_v2.lock.json"
        ],
        "candidate_membership_changed": False,
        "candidate_order_changed": False,
        "bm25_scores_changed": False,
        "provenance_semantics_changed": False,
    }
    write_json(lock_path, lock)
    lock_hash = sha256(lock_path)

    rq2_manifest_path = ROOT / "data/gold/rq2/manifest.json"
    rq2_manifest = json.loads(rq2_manifest_path.read_text(encoding="utf-8-sig"))
    rq2_manifest["current_frozen_inputs"] = {
        "binding_version": "schema_clean_v1",
        "bound_at": "2026-11-02",
        "candidate_pool_path": "data/output/rq1/shared/v2/query_candidates_v2.jsonl",
        "candidate_pool_sha256": pool_hash,
        "candidate_lock_path": "data/output/rq1/shared/v2/query_candidates_v2.lock.json",
        "candidate_lock_sha256": lock_hash,
        "chunks_path": "data/chunks/chunks.jsonl",
        "chunks_sha256": active_chunks_hash,
        "binding_is_content_equivalent_to_previous_pool": True,
        "candidate_membership_changed": False,
        "candidate_order_changed": False,
        "ranking_scores_changed": False,
    }
    rq2_manifest["schema_cleanup"] = {
        "version": "persisted_context_v2",
        "removed_context_fields": list(REMOVED_CONTEXT_FIELDS),
        "rq2_gold_or_annotation_payload_changed": False,
        "historical_evaluation_manifests_preserved": True,
    }
    write_json(rq2_manifest_path, rq2_manifest)

    post_hashes = {
        relative_path: sha256(ROOT / relative_path)
        for relative_path in (*DATA_TARGETS, *CONTROL_TARGETS)
    }
    post_hashes["data/output/rq1/shared/v2/query_candidates_v2.lock.json"] = lock_hash

    migration_manifest = {
        "migration": "final_schema_cleanup_20261102",
        "status": "COMPLETE_AND_FROZEN",
        "scope": "Remove unused parsing-time quality scores from persisted active schemas",
        "removed_context_fields": list(REMOVED_CONTEXT_FIELDS),
        "retained_score_fields": {
            "lexical_score": "BM25 retrieval score; required by pool validation",
            "base_score": "Required by Hard/Soft ranking and tie-breaking",
        },
        "changed_files": {
            relative_path: {
                "before_sha256": pre_hashes[relative_path],
                "after_sha256": post_hashes[relative_path],
                "records": record_counts.get(relative_path),
                "removed_field_instances": removal_counts.get(relative_path, 0),
            }
            for relative_path in (*DATA_TARGETS, *CONTROL_TARGETS)
        },
        "new_frozen_hashes": {
            "chunks": active_chunks_hash,
            "candidate_pool": pool_hash,
            "candidate_lock": lock_hash,
            "candidate_provenance": sha256(
                ROOT / "data/gold/rq1/candidate_provenance.jsonl"
            ),
            "unique_candidates": sha256(
                ROOT / "data/output/rq1/shared/unique_candidates_for_provenance.jsonl"
            ),
        },
        "invariants": {
            "active_chunks_equal_corpus_snapshot": True,
            "query_count": pool_counts[0],
            "candidate_entries": pool_counts[1],
            "unique_candidate_chunks": pool_counts[2],
            "candidate_membership_unchanged": True,
            "candidate_rank_order_unchanged": True,
            "lexical_and_base_scores_unchanged": True,
            "all_non_removed_fields_byte_semantically_equal": True,
            "rq2_gold_and_annotation_files_rewritten": False,
        },
        "historical_artifacts": {
            "policy": "Historical result manifests retain the hashes used when those runs were produced.",
            "pre_cleanup_root": str(BACKUP_ROOT.relative_to(ROOT)).replace("\\", "/"),
        },
    }
    MIGRATION_ROOT.mkdir(parents=True, exist_ok=True)
    write_json(MIGRATION_ROOT / "manifest.json", migration_manifest)

    print(json.dumps(migration_manifest["new_frozen_hashes"], indent=2))


if __name__ == "__main__":
    main()
