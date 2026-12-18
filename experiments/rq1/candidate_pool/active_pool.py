"""Promote a frozen compact BM25 ranking into the canonical active dataset."""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path
from typing import Any

from src.provenance.query_provenance import extract_query_provenance
from src.retrieval.retriever import candidate_record
from experiments.rq1.candidate_pool.common import (
    JsonObject,
    atomic_write_json,
    atomic_write_jsonl,
    is_finite_number,
    query_fingerprint,
    read_json_records,
    sha256_file,
)


def _load_rows(path: Path) -> list[JsonObject]:
    rows, errors = read_json_records(path)
    if errors:
        raise ValueError(f"Cannot parse {path}: {errors}")
    return rows


def promote_frozen_pool(
    *,
    compact_pool_path: Path,
    compact_manifest_path: Path,
    query_path: Path,
    corpus_path: Path,
    annotation_working_path: Path,
    candidate_output_path: Path,
    candidate_lock_path: Path,
    annotation_output_path: Path,
    report_path: Path,
) -> JsonObject:
    """Materialize full candidates and publish schema-compatible annotations."""
    compact_manifest = json.loads(compact_manifest_path.read_text(encoding="utf-8"))
    if not isinstance(compact_manifest, dict) or compact_manifest.get("status") != "FROZEN":
        raise ValueError("Compact candidate manifest is not FROZEN.")
    if compact_manifest.get("candidate_file_sha256") != sha256_file(compact_pool_path):
        raise ValueError("Compact candidate pool checksum differs from its frozen manifest.")
    if compact_manifest.get("corpus_sha256") != sha256_file(corpus_path):
        raise ValueError("Corpus checksum differs from the frozen candidate manifest.")

    compact_pool = _load_rows(compact_pool_path)
    queries = _load_rows(query_path)
    corpus = _load_rows(corpus_path)
    working_rows = _load_rows(annotation_working_path)
    if len(compact_pool) != 87 or len(queries) != 87:
        raise ValueError("RQ1a promotion requires exactly 87 queries.")

    query_by_id: dict[str, JsonObject] = {}
    for row in queries:
        query_id = row.get("query_id")
        if not isinstance(query_id, str) or query_id in query_by_id:
            raise ValueError(f"Invalid or duplicate query_id: {query_id!r}")
        query_by_id[query_id] = row

    corpus_by_id: dict[str, JsonObject] = {}
    for row in corpus:
        chunk_id = row.get("chunk_id")
        if not isinstance(chunk_id, str) or chunk_id in corpus_by_id:
            raise ValueError(f"Invalid or duplicate corpus chunk_id: {chunk_id!r}")
        corpus_by_id[chunk_id] = row

    working_by_pair: dict[tuple[str, str], JsonObject] = {}
    for row in working_rows:
        query_id = row.get("query_id")
        chunk_id = row.get("chunk_id")
        key = query_id, chunk_id
        if not isinstance(query_id, str) or not isinstance(chunk_id, str) or key in working_by_pair:
            raise ValueError(f"Invalid or duplicate working annotation pair: {key!r}")
        working_by_pair[key] = row

    companies = {
        str(metadata.get("company"))
        for chunk in corpus
        if isinstance((metadata := chunk.get("document_metadata")), dict)
        and metadata.get("company")
    }
    candidate_rows: list[JsonObject] = []
    annotation_rows: list[JsonObject] = []
    seen_pairs: set[tuple[str, str]] = set()
    annotation_statuses: Counter[str] = Counter()

    for pool_row in compact_pool:
        query_id = pool_row.get("query_id")
        query = pool_row.get("query")
        query_record = query_by_id.get(str(query_id))
        if query_record is None or query_record.get("query") != query:
            raise ValueError(f"Frozen pool query differs from canonical query: {query_id!r}")
        candidates = pool_row.get("candidates")
        if not isinstance(candidates, list) or len(candidates) != 30:
            raise ValueError(f"Query {query_id} does not contain exactly 30 candidates.")
        ranks = [candidate.get("rank") for candidate in candidates]
        if ranks != list(range(1, 31)):
            raise ValueError(f"Query {query_id} ranks are not contiguous from 1 to 30.")
        raw_scores = [candidate.get("bm25_score") for candidate in candidates]
        if not all(is_finite_number(score) for score in raw_scores):
            raise ValueError(f"Query {query_id} contains an invalid BM25 score.")
        if any(float(right) > float(left) for left, right in zip(raw_scores, raw_scores[1:])):
            raise ValueError(f"Query {query_id} candidates are not sorted by BM25 score.")
        maximum = max((float(score) for score in raw_scores), default=0.0)

        materialized: list[JsonObject] = []
        for compact_candidate in candidates:
            rank = compact_candidate["rank"]
            chunk_id = compact_candidate.get("chunk_id")
            chunk = corpus_by_id.get(str(chunk_id))
            if chunk is None:
                raise ValueError(f"Candidate {chunk_id!r} is absent from the final corpus.")
            pair = str(query_id), str(chunk_id)
            if pair in seen_pairs:
                raise ValueError(f"Duplicate final query-candidate pair: {pair!r}")
            seen_pairs.add(pair)
            normalized = float(compact_candidate["bm25_score"]) / maximum if maximum > 0 else 0.0
            materialized.append(candidate_record(chunk, rank, normalized))

            working = working_by_pair.get(pair)
            if working is None:
                raise ValueError(f"Missing working annotation for final pair: {pair!r}")
            status = working.get("annotation_status")
            relevance = working.get("relevance")
            if status in {"REUSED", "ANNOTATED"}:
                if relevance not in {0, 1} or isinstance(relevance, bool):
                    raise ValueError(f"Completed annotation has invalid relevance: {pair!r}")
                output_status = "ANNOTATED"
            elif status in {"TO_ANNOTATE", "UNANNOTATED"}:
                if relevance is not None:
                    raise ValueError(f"Unannotated pair unexpectedly has relevance: {pair!r}")
                output_status = "UNANNOTATED"
            elif status == "NEEDS_REVIEW":
                if relevance is not None:
                    raise ValueError(f"NEEDS_REVIEW pair unexpectedly has relevance: {pair!r}")
                output_status = "NEEDS_REVIEW"
            else:
                raise ValueError(f"Unsupported annotation status for {pair!r}: {status!r}")
            annotation_statuses[output_status] += 1
            annotation_rows.append(
                {
                    "query_id": query_id,
                    "chunk_id": chunk_id,
                    "relevance": relevance,
                    "negative_type": working.get("negative_type"),
                    "annotation_status": output_status,
                    "annotation_note": working.get("annotation_note", ""),
                    "annotator": working.get("annotator"),
                }
            )

        candidate_rows.append(
            {
                "query_id": query_id,
                "query": query,
                "query_provenance": extract_query_provenance(str(query), companies),
                "candidates": materialized,
            }
        )

    if set(working_by_pair) != seen_pairs:
        raise ValueError("Working annotation pairs do not exactly match the frozen Top-30 pool.")
    if len(seen_pairs) != 2610 or len(annotation_rows) != 2610:
        raise ValueError("RQ1a promotion requires exactly 2,610 unique query-candidate pairs.")

    atomic_write_jsonl(candidate_output_path, candidate_rows)
    output_sha256 = sha256_file(candidate_output_path)
    lock: JsonObject = {
        "schema_version": "1.0",
        "state": "LOCKED",
        "status": "FROZEN",
        "retrieval": "bm25-v1",
        "retriever": "BM25",
        "top_n": 30,
        "candidate_depth": 30,
        "query_count": len(candidate_rows),
        "candidate_entries": len(seen_pairs),
        "chunk_count": len(corpus),
        "query_fingerprint": query_fingerprint(queries),
        "query_file": str(query_path),
        "query_file_sha256": sha256_file(query_path),
        "corpus_file": str(corpus_path),
        "corpus_sha256": sha256_file(corpus_path),
        "candidate_file": str(candidate_output_path),
        "candidate_file_sha256": output_sha256,
        "output_sha256": output_sha256,
        "source_compact_pool": str(compact_pool_path),
        "source_compact_pool_sha256": sha256_file(compact_pool_path),
        "rank_changed_during_promotion": False,
        "retrieval_rerun_during_promotion": False,
        "bm25": compact_manifest.get("bm25"),
    }
    atomic_write_json(candidate_lock_path, lock)
    atomic_write_jsonl(annotation_output_path, annotation_rows)

    report: JsonObject = {
        "status": "PASS",
        "query_count": len(candidate_rows),
        "candidate_entries": len(seen_pairs),
        "unique_candidate_chunks": len({chunk_id for _, chunk_id in seen_pairs}),
        "annotation_status": dict(sorted(annotation_statuses.items())),
        "relevance_1": sum(row["relevance"] == 1 for row in annotation_rows),
        "relevance_0": sum(row["relevance"] == 0 for row in annotation_rows),
        "relevance_unannotated": sum(row["relevance"] is None for row in annotation_rows),
        "candidate_output": str(candidate_output_path),
        "candidate_output_sha256": output_sha256,
        "candidate_lock": str(candidate_lock_path),
        "candidate_lock_sha256": sha256_file(candidate_lock_path),
        "annotation_output": str(annotation_output_path),
        "annotation_output_sha256": sha256_file(annotation_output_path),
        "source_compact_pool_preserved": sha256_file(compact_pool_path)
        == compact_manifest.get("candidate_file_sha256"),
        "gold_relevance_inferred": False,
    }
    atomic_write_json(report_path, report)
    return report


def validate_active_dataset(
    *,
    compact_pool_path: Path,
    candidate_pool_path: Path,
    corpus_path: Path,
    annotation_path: Path,
    unique_candidates_path: Path,
    candidate_provenance_path: Path,
    gold_evidence_path: Path,
) -> JsonObject:
    """Validate the canonical active pool and its current annotation datasets."""
    compact = _load_rows(compact_pool_path)
    active = _load_rows(candidate_pool_path)
    corpus = {row["chunk_id"]: row for row in _load_rows(corpus_path)}
    annotations = _load_rows(annotation_path)
    unique_candidates = _load_rows(unique_candidates_path)
    provenance = _load_rows(candidate_provenance_path)
    gold = _load_rows(gold_evidence_path)

    compact_ranking = [
        (row["query_id"], [candidate["chunk_id"] for candidate in row["candidates"]])
        for row in compact
    ]
    active_ranking = [
        (row["query_id"], [candidate["chunk_id"] for candidate in row["candidates"]])
        for row in active
    ]
    if compact_ranking != active_ranking:
        raise ValueError("Active pool changed query order, candidate order, or chunk IDs.")

    top_level_fields = {"query_id", "query", "query_provenance", "candidates"}
    candidate_fields = {
        "rank", "chunk_id", "document_id", "source_file", "source_location",
        "chunk_type", "text", "context", "document_metadata", "lexical_score",
        "base_score",
    }
    annotation_fields = {
        "query_id", "chunk_id", "relevance", "negative_type", "annotation_status",
        "annotation_note", "annotator",
    }
    if any(set(row) != top_level_fields for row in active):
        raise ValueError("Active candidate-pool query schema is not canonical.")
    if any(
        set(candidate) != candidate_fields
        for row in active
        for candidate in row["candidates"]
    ):
        raise ValueError("Active candidate schema is not canonical.")
    if any(
        [candidate["rank"] for candidate in row["candidates"]] != list(range(1, 31))
        for row in active
    ):
        raise ValueError("Active candidate ranks are not contiguous from 1 to 30.")

    pairs = [
        (row["query_id"], candidate["chunk_id"])
        for row in active
        for candidate in row["candidates"]
    ]
    if len(pairs) != 2610 or len(set(pairs)) != 2610:
        raise ValueError("Active pool must contain 2,610 unique query-candidate pairs.")
    if len(annotations) != len(pairs) or any(set(row) != annotation_fields for row in annotations):
        raise ValueError("Candidate annotations do not use the canonical seven-field schema.")
    annotation_pairs = [(row["query_id"], row["chunk_id"]) for row in annotations]
    if annotation_pairs != pairs:
        raise ValueError("Candidate annotations do not follow frozen pool order exactly.")

    final_chunk_ids = {chunk_id for _, chunk_id in pairs}
    unique_ids = [row.get("chunk_id") for row in unique_candidates]
    provenance_ids = [row.get("chunk_id") for row in provenance]
    if (
        len(unique_ids) != len(set(unique_ids))
        or len(provenance_ids) != len(set(provenance_ids))
        or set(unique_ids) != final_chunk_ids
        or set(provenance_ids) != final_chunk_ids
    ):
        raise ValueError("Unique candidates and candidate provenance do not match the active pool.")
    for row in provenance:
        chunk = corpus.get(row["chunk_id"])
        if chunk is None or row.get("text") != chunk.get("text"):
            raise ValueError(f"Candidate provenance content mismatch: {row.get('chunk_id')}")

    expected_retained_ids = [f"Q{number:03d}" for number in range(1, 23)]
    if [row.get("query_id") for row in gold] != expected_retained_ids:
        raise ValueError("Interim Gold evidence must contain retained Q001-Q022 only.")
    positives: dict[str, list[str]] = {
        query_id: [
            row["chunk_id"]
            for row in annotations
            if row["query_id"] == query_id and row["relevance"] == 1
        ]
        for query_id in expected_retained_ids
    }
    if any(row.get("gold_evidence") != positives[row["query_id"]] for row in gold):
        raise ValueError("Retained Gold evidence differs from reused positive annotations.")

    return {
        "status": "PASS",
        "query_count": len(active),
        "candidate_entries": len(pairs),
        "unique_candidate_chunks": len(final_chunk_ids),
        "annotation_status": dict(sorted(Counter(row["annotation_status"] for row in annotations).items())),
        "candidate_provenance_status": dict(
            sorted(Counter(row["annotation_status"] for row in provenance).items())
        ),
        "interim_gold_evidence_queries": len(gold),
        "new_query_gold_evidence_pending": 65,
        "compact_pool_preserved": True,
    }
