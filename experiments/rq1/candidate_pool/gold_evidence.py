"""Build final per-query Gold evidence only from completed relevance annotations."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from experiments.rq1.candidate_pool.common import JsonObject, atomic_write_jsonl, read_json_records


def build_gold_evidence(
    query_path: Path,
    candidate_pool_path: Path,
    candidate_annotations_path: Path,
    output_path: Path,
) -> list[JsonObject]:
    """Write Gold chunk IDs after every frozen query-candidate pair is annotated."""
    queries, query_errors = read_json_records(query_path)
    pool, pool_errors = read_json_records(candidate_pool_path)
    annotations, annotation_errors = read_json_records(candidate_annotations_path)
    parse_errors = query_errors + pool_errors + annotation_errors
    if parse_errors:
        raise ValueError(f"Cannot build Gold evidence because inputs are invalid: {parse_errors}")

    query_ids = [row.get("query_id") for row in queries]
    pool_query_ids = [row.get("query_id") for row in pool]
    if len(query_ids) != len(set(query_ids)) or pool_query_ids != query_ids:
        raise ValueError("Query IDs/order differ between the canonical query file and candidate pool.")

    annotation_by_pair: dict[tuple[str, str], dict[str, Any]] = {}
    for row in annotations:
        query_id = row.get("query_id")
        chunk_id = row.get("chunk_id")
        if not isinstance(query_id, str) or not isinstance(chunk_id, str):
            raise ValueError("Candidate annotation has an invalid query_id or chunk_id.")
        key = query_id, chunk_id
        if key in annotation_by_pair:
            raise ValueError(f"Duplicate candidate annotation pair: {key!r}")
        if row.get("annotation_status") != "ANNOTATED":
            raise ValueError(f"Candidate annotation is not complete: {key!r}")
        relevance = row.get("relevance")
        if relevance not in {0, 1} or isinstance(relevance, bool):
            raise ValueError(f"Candidate annotation has invalid relevance: {key!r}")
        if relevance == 1 and row.get("negative_type") is not None:
            raise ValueError(f"Relevant candidate has a negative_type: {key!r}")
        annotation_by_pair[key] = row

    expected_pairs: set[tuple[str, str]] = set()
    output: list[JsonObject] = []
    for query_row in pool:
        query_id = query_row["query_id"]
        candidates = query_row.get("candidates")
        if not isinstance(candidates, list):
            raise ValueError(f"Candidate list is invalid for query {query_id}.")
        gold_ids: list[str] = []
        for candidate in candidates:
            chunk_id = candidate.get("chunk_id") if isinstance(candidate, dict) else None
            if not isinstance(chunk_id, str):
                raise ValueError(f"Candidate ID is invalid for query {query_id}.")
            key = query_id, chunk_id
            if key in expected_pairs:
                raise ValueError(f"Duplicate candidate pair in frozen pool: {key!r}")
            expected_pairs.add(key)
            annotation = annotation_by_pair.get(key)
            if annotation is None:
                raise ValueError(f"Frozen candidate has no annotation: {key!r}")
            if annotation["relevance"] == 1:
                gold_ids.append(chunk_id)
        output.append({"query_id": query_id, "gold_evidence": gold_ids})

    extra_pairs = set(annotation_by_pair) - expected_pairs
    if extra_pairs:
        raise ValueError(f"Annotations contain non-frozen candidate pairs: {sorted(extra_pairs)[:8]}")
    atomic_write_jsonl(output_path, output)
    return output
