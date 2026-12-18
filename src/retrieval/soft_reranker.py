"""Rerank every frozen candidate using BM25 and shared provenance scores."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Mapping

from src.utils.io import write_jsonl
from src.utils.provenance_matching import (
    PROVENANCE_MODES,
    compute_field_matches,
    compute_provenance_score,
    ensure_gold_provenance_available,
    load_gold_candidate_provenance,
    query_provenance_specification,
    resolve_candidate_provenance,
)


def _query_lookup(queries: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    lookup: dict[str, dict[str, Any]] = {}
    for row in queries:
        query_id = row.get("query_id")
        if not isinstance(query_id, str) or query_id in lookup:
            raise ValueError(f"Invalid or duplicate query_id: {query_id}")
        lookup[query_id] = row
    return lookup


def _normalized_base_scores(candidates: list[dict[str, Any]], epsilon: float) -> list[float]:
    scores: list[float] = []
    for candidate in candidates:
        try:
            scores.append(float(candidate["base_score"]))
        except (KeyError, TypeError, ValueError) as exc:
            raise ValueError(
                f"Invalid base_score for chunk_id={candidate.get('chunk_id')}"
            ) from exc
    minimum = min(scores, default=0.0)
    maximum = max(scores, default=0.0)
    if maximum - minimum <= epsilon:
        return [1.0] * len(scores)
    return [(score - minimum) / (maximum - minimum + epsilon) for score in scores]


def run_soft_reranking(
    queries: list[dict[str, Any]],
    frozen_pool: list[dict[str, Any]],
    *,
    provenance_mode: str,
    candidate_provenance_path: Path | None = None,
    soft_lambda: float,
    field_weights: Mapping[str, float],
    output_path: Path | None = None,
    epsilon: float = 1e-12,
) -> list[dict[str, Any]]:
    """Return all frozen candidates sorted by deterministic combined score."""
    if provenance_mode not in PROVENANCE_MODES:
        raise ValueError(f"Unsupported provenance_mode: {provenance_mode}")
    if not 0.0 <= soft_lambda <= 1.0:
        raise ValueError("soft_lambda must be between 0 and 1")
    if epsilon <= 0:
        raise ValueError("epsilon must be positive")
    query_by_id = _query_lookup(queries)
    gold_lookup: Mapping[str, Mapping[str, Any]] = {}
    if provenance_mode == "gold":
        if candidate_provenance_path is None:
            raise ValueError("Gold provenance requires a candidate annotation file")
        gold_lookup = load_gold_candidate_provenance(candidate_provenance_path)
        ensure_gold_provenance_available(frozen_pool, gold_lookup)

    output: list[dict[str, Any]] = []
    for pool_row in frozen_pool:
        query_id = pool_row.get("query_id")
        if query_id not in query_by_id:
            raise ValueError(f"Frozen pool contains unknown query_id: {query_id}")
        query_provenance, required_fields = query_provenance_specification(query_by_id[query_id])
        candidates = pool_row.get("candidates")
        if not isinstance(candidates, list):
            raise ValueError(f"Frozen pool query {query_id} has invalid candidates")
        bm25_values = _normalized_base_scores(candidates, epsilon)
        scored: list[dict[str, Any]] = []
        for candidate, bm25_norm in zip(candidates, bm25_values, strict=True):
            candidate_provenance = resolve_candidate_provenance(
                candidate, provenance_mode, gold_lookup,
            )
            field_matches = compute_field_matches(
                query_provenance, candidate_provenance, required_fields,
            )
            provenance_score = compute_provenance_score(field_matches, field_weights)
            final_score = (1.0 - soft_lambda) * bm25_norm + soft_lambda * provenance_score
            scored.append({
                "final_rank": None,
                "original_rank": candidate.get("rank"),
                "chunk_id": candidate.get("chunk_id"),
                "base_score": candidate.get("base_score"),
                "bm25_norm": round(bm25_norm, 12),
                "field_matches": field_matches,
                "provenance_score": round(provenance_score, 12),
                "final_score": round(final_score, 12),
                "_sort_score": final_score,
            })
        scored.sort(key=lambda row: (
            -row["_sort_score"],
            -float(row["base_score"]),
            int(row["original_rank"]),
            str(row["chunk_id"]),
        ))
        for final_rank, record in enumerate(scored, 1):
            record["final_rank"] = final_rank
            record.pop("_sort_score")
        output.append({
            "query_id": query_id,
            "method": "soft_provenance_reranking",
            "provenance_mode": provenance_mode,
            "lambda": soft_lambda,
            "required_fields": required_fields,
            "field_weights": {field: float(field_weights.get(field, 1.0)) for field in required_fields},
            "candidate_count": len(candidates),
            "ranking": scored,
        })
    if output_path is not None:
        write_jsonl(output_path, output)
    return output
