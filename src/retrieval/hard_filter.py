"""Filter a frozen candidate pool by exact shared provenance compatibility."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Mapping

from src.utils.io import write_jsonl
from src.utils.provenance_matching import (
    PROVENANCE_MODES,
    compute_field_matches,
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


def run_hard_filtering(
    queries: list[dict[str, Any]],
    frozen_pool: list[dict[str, Any]],
    *,
    provenance_mode: str,
    candidate_provenance_path: Path | None = None,
    output_path: Path | None = None,
) -> list[dict[str, Any]]:
    """Keep candidates matching every query-specific required field."""
    if provenance_mode not in PROVENANCE_MODES:
        raise ValueError(f"Unsupported provenance_mode: {provenance_mode}")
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
        kept: list[dict[str, Any]] = []
        filtered: list[dict[str, Any]] = []
        candidates = pool_row.get("candidates")
        if not isinstance(candidates, list):
            raise ValueError(f"Frozen pool query {query_id} has invalid candidates")
        for candidate in candidates:
            candidate_provenance = resolve_candidate_provenance(
                candidate, provenance_mode, gold_lookup,
            )
            field_matches = compute_field_matches(
                query_provenance, candidate_provenance, required_fields,
            )
            is_kept = all(score == 1.0 for score in field_matches.values())
            record = {
                "final_rank": len(kept) + 1 if is_kept else None,
                "original_rank": candidate.get("rank"),
                "chunk_id": candidate.get("chunk_id"),
                "base_score": candidate.get("base_score"),
                "hard_score": candidate.get("base_score") if is_kept else None,
                "field_matches": field_matches,
                "kept": is_kept,
            }
            if is_kept:
                kept.append(record)
            else:
                record["failed_fields"] = [
                    field for field, score in field_matches.items() if score != 1.0
                ]
                filtered.append(record)
        output.append({
            "query_id": query_id,
            "method": "hard_filtering",
            "provenance_mode": provenance_mode,
            "required_fields": required_fields,
            "input_candidate_count": len(candidates),
            "kept_candidate_count": len(kept),
            "ranking": kept,
            "filtered_candidates": filtered,
        })
    if output_path is not None:
        write_jsonl(output_path, output)
    return output
