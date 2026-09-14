"""Rank chunks using only query/chunk content and return a fixed candidate pool."""

from __future__ import annotations

from copy import deepcopy
from typing import Any

from src.retrieval.indexer import BM25Index


def source_location(chunk: dict[str, Any]) -> dict[str, Any]:
    """Return the canonical source location stored in candidate records."""
    existing = chunk.get("source_location")
    if isinstance(existing, dict):
        return deepcopy(existing)
    context = chunk.get("context") if isinstance(chunk.get("context"), dict) else {}
    location: dict[str, Any] = {"page": chunk.get("page")}
    if context.get("source_bbox") is not None:
        location["bbox"] = deepcopy(context["source_bbox"])
    return location


def candidate_record(
    chunk: dict[str, Any], rank: int, normalized_score: float,
) -> dict[str, Any]:
    """Materialize one ranked chunk using the canonical candidate-pool schema."""
    score = round(normalized_score, 8)
    return {
        "rank": rank,
        "chunk_id": chunk.get("chunk_id"),
        "document_id": chunk.get("document_id"),
        "source_file": chunk.get("source_file"),
        "source_location": source_location(chunk),
        "chunk_type": chunk.get("chunk_type"),
        "text": chunk.get("text"),
        "context": deepcopy(chunk.get("context") or {}),
        "document_metadata": deepcopy(chunk.get("document_metadata") or {}),
        "lexical_score": score,
        "base_score": score,
    }


def retrieve(index: BM25Index, query: str, top_n: int) -> list[dict[str, Any]]:
    if top_n <= 0:
        return []
    raw_scores = index.scores(query)
    order = sorted(
        range(len(index.chunks)),
        key=lambda i: (-raw_scores[i], str(index.chunks[i].get("chunk_id") or "")),
    )[:min(top_n, len(index.chunks))]
    maximum = max((raw_scores[index_value] for index_value in order), default=0.0)
    candidates: list[dict[str, Any]] = []
    for rank, position in enumerate(order, 1):
        chunk = index.chunks[position]
        score = raw_scores[position] / maximum if maximum > 0 else 0.0
        candidates.append(candidate_record(chunk, rank, score))
    return candidates
