"""Exact query-chunk relevance annotation reuse for the final RQ1a pool."""

from __future__ import annotations

from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

from experiments.rq1.candidate_pool.common import (
    JsonObject,
    Issue,
    atomic_write_json,
    atomic_write_jsonl,
    duplicate_values,
    issue,
    read_json_records,
    sha256_file,
    text_sha256,
)


LEGACY_QUERY_IDS = frozenset(f"Q{number:03d}" for number in range(1, 23))
NEW_QUERY_IDS = frozenset(f"Q{number:03d}" for number in range(25, 90))


def _load_json_object(path: Path) -> JsonObject:
    import json

    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError(f"Expected JSON object in {path}")
    return value


def _candidate_pairs(pool: list[JsonObject]) -> tuple[dict[tuple[str, str], JsonObject], list[Issue]]:
    result: dict[tuple[str, str], JsonObject] = {}
    errors: list[Issue] = []
    for query_row in pool:
        query_id = query_row.get("query_id")
        candidates = query_row.get("candidates")
        if not isinstance(query_id, str) or not isinstance(candidates, list):
            errors.append(issue("Invalid candidate-pool query record.", query_id=query_id))
            continue
        for candidate in candidates:
            if not isinstance(candidate, dict):
                errors.append(issue("Invalid candidate object.", query_id=query_id))
                continue
            chunk_id = candidate.get("chunk_id") or candidate.get("evidence_id")
            if not isinstance(chunk_id, str) or not chunk_id:
                errors.append(issue("Candidate has no ID.", query_id=query_id))
                continue
            key = query_id, chunk_id
            if key in result:
                errors.append(issue("Duplicate query-candidate pair.", query_id=query_id, chunk_id=chunk_id))
            result[key] = candidate
    return result, errors


def reuse_old_annotations(
    final_candidate_path: Path,
    candidate_manifest_path: Path,
    final_corpus_path: Path,
    historical_candidate_path: Path,
    historical_annotation_path: Path,
    report_path: Path,
    working_set_path: Path,
) -> JsonObject:
    """Reuse labels only for exact, content-identical final query-chunk pairs."""
    historical_pool_hash_before = sha256_file(historical_candidate_path)
    historical_annotation_hash_before = sha256_file(historical_annotation_path)

    manifest = _load_json_object(candidate_manifest_path)
    final_pool, final_pool_parse_errors = read_json_records(final_candidate_path)
    corpus, corpus_parse_errors = read_json_records(final_corpus_path)
    historical_pool, historical_pool_parse_errors = read_json_records(historical_candidate_path)
    historical_annotations, annotation_parse_errors = read_json_records(historical_annotation_path)
    parse_errors = (
        final_pool_parse_errors
        + corpus_parse_errors
        + historical_pool_parse_errors
        + annotation_parse_errors
    )
    errors: list[Issue] = []

    if manifest.get("status") != "FROZEN":
        errors.append(issue("Candidate-pool manifest is not FROZEN."))
    if manifest.get("candidate_file_sha256") != sha256_file(final_candidate_path):
        errors.append(issue("Final candidate checksum differs from frozen manifest."))
    if manifest.get("corpus_sha256") != sha256_file(final_corpus_path):
        errors.append(issue("Final corpus checksum differs from frozen manifest."))

    corpus_by_id: dict[str, JsonObject] = {}
    for chunk in corpus:
        chunk_id = chunk.get("chunk_id") or chunk.get("evidence_id")
        if not isinstance(chunk_id, str) or not chunk_id:
            errors.append(issue("Final corpus chunk has no ID."))
            continue
        if chunk_id in corpus_by_id:
            errors.append(issue("Duplicate final corpus chunk ID.", chunk_id=chunk_id))
        corpus_by_id[chunk_id] = chunk

    final_pairs, final_pair_errors = _candidate_pairs(final_pool)
    old_pairs, old_pair_errors = _candidate_pairs(historical_pool)
    errors.extend(final_pair_errors)
    errors.extend(old_pair_errors)

    old_pool_queries = {
        row.get("query_id"): row
        for row in historical_pool
        if isinstance(row.get("query_id"), str)
    }
    final_pool_queries = {
        row.get("query_id"): row
        for row in final_pool
        if isinstance(row.get("query_id"), str)
    }
    for query_id in sorted(LEGACY_QUERY_IDS):
        old_row = old_pool_queries.get(query_id)
        final_row = final_pool_queries.get(query_id)
        if old_row is None:
            errors.append(issue("Historical candidate query is missing.", query_id=query_id))
        if final_row is None:
            errors.append(issue("Final candidate query is missing.", query_id=query_id))
        if old_row is not None and final_row is not None and old_row.get("query") != final_row.get("query"):
            errors.append(issue("Historical and final query text differ; labels cannot be reused.", query_id=query_id))

    relevant_annotations = [
        row for row in historical_annotations if row.get("query_id") in LEGACY_QUERY_IDS
    ]
    annotation_keys: list[str] = []
    annotation_by_pair: dict[tuple[str, str], JsonObject] = {}
    for row in relevant_annotations:
        query_id = row.get("query_id")
        chunk_id = row.get("chunk_id") or row.get("evidence_id")
        if not isinstance(query_id, str) or not isinstance(chunk_id, str) or not chunk_id:
            errors.append(issue("Historical annotation has no valid query/chunk ID."))
            continue
        annotation_keys.append(f"{query_id}\0{chunk_id}")
        key = query_id, chunk_id
        annotation_by_pair[key] = row
        relevance = row.get("relevance")
        if relevance not in (0, 1) or isinstance(relevance, bool):
            errors.append(issue("Historical relevance must be 0 or 1.", query_id=query_id, chunk_id=chunk_id))
        if row.get("annotation_status") != "ANNOTATED":
            errors.append(issue("Historical annotation is not ANNOTATED.", query_id=query_id, chunk_id=chunk_id))
        if key not in old_pairs:
            errors.append(issue("Historical annotation has no matching historical candidate.", query_id=query_id, chunk_id=chunk_id))

    for duplicate in duplicate_values(annotation_keys):
        query_id, chunk_id = duplicate.split("\0", 1)
        errors.append(issue("Duplicate historical annotation pair.", query_id=query_id, chunk_id=chunk_id))
    if len(relevant_annotations) != 440:
        errors.append(issue("Expected 440 historical annotations for Q001-Q022.", actual=len(relevant_annotations)))

    reusable: dict[tuple[str, str], JsonObject] = {}
    audit_rows: list[JsonObject] = []
    old_not_final_pool = 0
    old_in_corpus_not_final_pool = 0
    old_not_final_corpus = 0
    content_mismatch = 0
    query_stats: dict[str, Counter[str]] = defaultdict(Counter)

    for key, annotation in sorted(annotation_by_pair.items()):
        query_id, chunk_id = key
        old_candidate = old_pairs.get(key)
        final_chunk = corpus_by_id.get(chunk_id)
        in_final_pool = key in final_pairs
        if not in_final_pool:
            old_not_final_pool += 1
            query_stats[query_id]["old_not_in_final_pool"] += 1
        if final_chunk is None:
            old_not_final_corpus += 1
            query_stats[query_id]["old_not_in_final_corpus"] += 1
            audit_rows.append(
                {
                    "query_id": query_id,
                    "chunk_id": chunk_id,
                    "old_relevance": annotation.get("relevance"),
                    "status": "DROPPED_NOT_IN_FINAL_CORPUS",
                }
            )
            continue
        old_text = old_candidate.get("text") if isinstance(old_candidate, dict) else None
        current_text = final_chunk.get("text")
        if not isinstance(old_text, str) or not isinstance(current_text, str) or text_sha256(old_text) != text_sha256(current_text):
            content_mismatch += 1
            query_stats[query_id]["content_mismatch_not_reused"] += 1
            audit_rows.append(
                {
                    "query_id": query_id,
                    "chunk_id": chunk_id,
                    "old_relevance": annotation.get("relevance"),
                    "status": "CONTENT_MISMATCH_NOT_REUSED",
                }
            )
            continue
        if not in_final_pool:
            old_in_corpus_not_final_pool += 1
            audit_rows.append(
                {
                    "query_id": query_id,
                    "chunk_id": chunk_id,
                    "old_relevance": annotation.get("relevance"),
                    "status": "OLD_NOT_IN_FINAL_POOL",
                }
            )
            continue
        reusable[key] = annotation
        query_stats[query_id]["reused"] += 1

    working_rows: list[JsonObject] = []
    query_candidate_counts: Counter[str] = Counter()
    for query_row in final_pool:
        query_id = str(query_row.get("query_id"))
        candidates = query_row.get("candidates") or []
        for candidate in candidates:
            chunk_id = candidate.get("chunk_id") or candidate.get("evidence_id")
            key = query_id, str(chunk_id)
            previous = reusable.get(key)
            if previous is not None:
                working_rows.append(
                    {
                        "query_id": query_id,
                        "chunk_id": chunk_id,
                        "relevance": previous.get("relevance"),
                        "negative_type": previous.get("negative_type"),
                        "annotation_status": "ANNOTATED",
                        "annotation_note": previous.get("annotation_note", ""),
                        "annotator": previous.get("annotator"),
                    }
                )
            else:
                working_rows.append(
                    {
                        "query_id": query_id,
                        "chunk_id": chunk_id,
                        "relevance": None,
                        "negative_type": None,
                        "annotation_status": "UNANNOTATED",
                        "annotation_note": "",
                        "annotator": None,
                    }
                )
            query_candidate_counts[query_id] += 1

    if len(working_rows) != 2610:
        errors.append(issue("Working set must contain exactly 2610 final candidates.", actual=len(working_rows)))
    working_keys = [f"{row['query_id']}\0{row['chunk_id']}" for row in working_rows]
    if duplicate_values(working_keys):
        errors.append(issue("Working set contains duplicate query-chunk pairs."))
    if any(query_candidate_counts[query_id] != 30 for query_id in final_pool_queries):
        errors.append(issue("Every final query must contribute exactly 30 working-set records."))
    if any(key[0] in NEW_QUERY_IDS for key in reusable):
        errors.append(issue("A Q025-Q089 label was unexpectedly reused from the old Q001-Q022 artifact."))

    reused_count = len(reusable)
    q001_q022_total = sum(query_candidate_counts[query_id] for query_id in LEGACY_QUERY_IDS)
    q025_q089_total = sum(query_candidate_counts[query_id] for query_id in NEW_QUERY_IDS)
    per_query: list[JsonObject] = []
    for query_id in sorted(LEGACY_QUERY_IDS):
        reused = query_stats[query_id]["reused"]
        total = query_candidate_counts[query_id]
        per_query.append(
            {
                "query_id": query_id,
                "new_candidate_count": total,
                "reused": reused,
                "to_annotate": total - reused,
                "old_not_in_final_pool": query_stats[query_id]["old_not_in_final_pool"],
                "old_not_in_final_corpus": query_stats[query_id]["old_not_in_final_corpus"],
                "content_mismatch_not_reused": query_stats[query_id]["content_mismatch_not_reused"],
            }
        )

    historical_pool_hash_after = sha256_file(historical_candidate_path)
    historical_annotation_hash_after = sha256_file(historical_annotation_path)
    if historical_pool_hash_after != historical_pool_hash_before:
        errors.append(issue("Historical candidate artifact changed during reuse."))
    if historical_annotation_hash_after != historical_annotation_hash_before:
        errors.append(issue("Historical annotation artifact changed during reuse."))

    status = "PASS" if not parse_errors and not errors else "FAIL"
    report: JsonObject = {
        "status": status,
        "queries_with_old_annotations": len(LEGACY_QUERY_IDS),
        "old_annotation_entries": len(relevant_annotations),
        "final_candidate_entries_q001_q022": q001_q022_total,
        "final_candidate_entries_q025_q089": q025_q089_total,
        "total_final_candidate_entries": len(working_rows),
        "reused_annotations": reused_count,
        "new_annotations_required": len(working_rows) - reused_count,
        "q001_q022_to_annotate": q001_q022_total - reused_count,
        "q025_q089_reused": 0,
        "q025_q089_to_annotate": q025_q089_total,
        "old_candidates_not_in_final_pool": old_not_final_pool,
        "old_candidates_in_final_corpus_not_in_final_pool": old_in_corpus_not_final_pool,
        "old_candidates_not_in_final_corpus": old_not_final_corpus,
        "content_mismatch_not_reused": content_mismatch,
        "parse_errors": parse_errors,
        "errors": errors,
        "per_query": per_query,
        "old_annotation_audit": audit_rows,
        "historical_artifacts": {
            "candidate_path": str(historical_candidate_path),
            "candidate_sha256_before": historical_pool_hash_before,
            "candidate_sha256_after": historical_pool_hash_after,
            "annotation_path": str(historical_annotation_path),
            "annotation_sha256_before": historical_annotation_hash_before,
            "annotation_sha256_after": historical_annotation_hash_after,
            "preserved": historical_pool_hash_before == historical_pool_hash_after
            and historical_annotation_hash_before == historical_annotation_hash_after,
        },
        "working_set_path": str(working_set_path),
        "working_set_written": False,
        "reuse_policy": {
            "join_key": ["query_id", "chunk_id"],
            "content_hash_required": True,
            "rank_equality_required": False,
            "old_new_pool_union": False,
            "relevance_inferred": False,
        },
    }
    if status == "PASS":
        atomic_write_jsonl(working_set_path, working_rows)
        report["working_set_written"] = True
        report["working_set_sha256"] = sha256_file(working_set_path)
    atomic_write_json(report_path, report)
    return report
