"""Prepare a deduplicated Gold Candidate Provenance annotation dataset."""

from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Mapping

from src.utils.io import read_jsonl, write_jsonl


CANDIDATE_SOURCE_FIELDS = (
    "chunk_id",
    "document_id",
    "source_file",
    "source_location",
    "chunk_type",
    "text",
    "context",
    "document_metadata",
)
CONSISTENCY_FIELDS = CANDIDATE_SOURCE_FIELDS[1:]
ANNOTATION_FIELDS = (
    "gold_provenance",
    "provenance_source",
    "annotation_status",
    "annotation_note",
    "annotator",
)


@dataclass(frozen=True)
class CandidateProvenancePreparationStats:
    query_count: int
    candidate_pairs: int
    unique_chunks: int
    duplicate_appearances_removed: int
    existing_annotated_preserved: int
    existing_unannotated_preserved: int
    new_unannotated_created: int
    candidate_provenance_records: int
    orphan_records: int


def _canonical_candidate(candidate: Mapping[str, Any]) -> dict[str, Any]:
    return {
        field: deepcopy(candidate.get(field))
        for field in CANDIDATE_SOURCE_FIELDS
    }


def _page_sort_key(record: Mapping[str, Any]) -> tuple[int, int | str]:
    location = record.get("source_location")
    page = location.get("page") if isinstance(location, Mapping) else None
    try:
        return 0, int(page)
    except (TypeError, ValueError):
        return 1, str(page or "")


def _candidate_sort_key(record: Mapping[str, Any]) -> tuple[Any, ...]:
    return (
        str(record.get("document_id") or ""),
        _page_sort_key(record),
        str(record.get("chunk_id") or ""),
    )


def _deduplicate_candidates(
    frozen_pool: list[dict[str, Any]],
) -> tuple[list[dict[str, Any]], int]:
    unique: dict[str, dict[str, Any]] = {}
    candidate_pairs = 0
    for query_index, query_row in enumerate(frozen_pool, 1):
        query_id = query_row.get("query_id")
        if not isinstance(query_id, str) or not query_id:
            raise ValueError(f"Frozen query record {query_index} has an invalid query_id")
        candidates = query_row.get("candidates")
        if not isinstance(candidates, list):
            raise ValueError(f"Frozen query {query_id} has invalid candidates")
        for candidate_index, candidate in enumerate(candidates, 1):
            if not isinstance(candidate, Mapping):
                raise ValueError(
                    f"Frozen query {query_id} candidate {candidate_index} is not an object"
                )
            chunk_id = candidate.get("chunk_id")
            if not isinstance(chunk_id, str) or not chunk_id:
                raise ValueError(
                    f"Frozen query {query_id} candidate {candidate_index} has invalid chunk_id"
                )
            original_rank = candidate.get("rank")
            if not isinstance(original_rank, int) or original_rank < 1:
                raise ValueError(
                    f"Frozen candidate {chunk_id} has invalid original rank: {original_rank}"
                )
            candidate_pairs += 1
            appearance = {"query_id": query_id, "original_rank": original_rank}
            canonical = _canonical_candidate(candidate)
            if chunk_id not in unique:
                unique[chunk_id] = {
                    **canonical,
                    "appears_in_queries": [appearance],
                }
                continue
            existing = unique[chunk_id]
            inconsistent = [
                field for field in CONSISTENCY_FIELDS
                if existing.get(field) != canonical.get(field)
            ]
            if inconsistent:
                raise ValueError(
                    "Duplicate chunk_id has inconsistent candidate content: "
                    f"{chunk_id}; fields={inconsistent}"
                )
            existing["appears_in_queries"].append(appearance)
    return sorted(unique.values(), key=_candidate_sort_key), candidate_pairs


def _load_existing_annotations(path: Path) -> tuple[list[dict[str, Any]], dict[str, dict[str, Any]]]:
    rows = read_jsonl(path) if path.exists() else []
    lookup: dict[str, dict[str, Any]] = {}
    for index, row in enumerate(rows, 1):
        chunk_id = row.get("chunk_id")
        if not isinstance(chunk_id, str) or not chunk_id:
            raise ValueError(f"Existing candidate provenance record {index} has invalid chunk_id")
        if chunk_id in lookup:
            raise ValueError(f"Duplicate chunk_id in existing candidate provenance: {chunk_id}")
        lookup[chunk_id] = row
    return rows, lookup


def _blank_annotation() -> dict[str, Any]:
    return {
        "gold_provenance": {
            "company": None,
            "reporting_period": None,
            "evidence_periods": [],
            "scope": None,
            "statement_type": None,
        },
        "provenance_source": {
            "company": None,
            "reporting_period": None,
            "evidence_periods": None,
            "scope": None,
            "statement_type": None,
        },
        "annotation_status": "UNANNOTATED",
        "annotation_note": "",
        "annotator": "058",
    }


def _merge_candidate_provenance(
    unique_candidates: list[dict[str, Any]],
    existing_rows: list[dict[str, Any]],
    existing_lookup: dict[str, dict[str, Any]],
) -> tuple[list[dict[str, Any]], set[str], int, int, int]:
    frozen_ids = {str(row["chunk_id"]) for row in unique_candidates}
    annotated_preserved = 0
    unannotated_preserved = 0
    new_created = 0
    merged: list[dict[str, Any]] = []

    for candidate in unique_candidates:
        chunk_id = str(candidate["chunk_id"])
        existing = existing_lookup.get(chunk_id)
        if existing is None:
            merged.append({**deepcopy(candidate), **_blank_annotation()})
            new_created += 1
            continue
        record = deepcopy(existing)
        for field in CANDIDATE_SOURCE_FIELDS:
            record[field] = deepcopy(candidate.get(field))
        record["appears_in_queries"] = deepcopy(candidate["appears_in_queries"])
        defaults = _blank_annotation()
        for field in ANNOTATION_FIELDS:
            record.setdefault(field, deepcopy(defaults[field]))
        merged.append(record)
        if existing.get("annotation_status") == "ANNOTATED":
            annotated_preserved += 1
        else:
            unannotated_preserved += 1

    orphan_ids = set(existing_lookup) - frozen_ids
    merged.extend(deepcopy(row) for row in existing_rows if row.get("chunk_id") in orphan_ids)
    return (
        sorted(merged, key=_candidate_sort_key),
        orphan_ids,
        annotated_preserved,
        unannotated_preserved,
        new_created,
    )


def _validate_outputs(
    unique_candidates: list[dict[str, Any]],
    candidate_provenance: list[dict[str, Any]],
    existing_lookup: dict[str, dict[str, Any]],
    new_chunk_ids: set[str],
) -> None:
    unique_ids = [str(row.get("chunk_id")) for row in unique_candidates]
    if len(unique_ids) != len(set(unique_ids)):
        raise RuntimeError("Duplicate chunk_id in unique candidate output")
    provenance_ids = [str(row.get("chunk_id")) for row in candidate_provenance]
    if len(provenance_ids) != len(set(provenance_ids)):
        raise RuntimeError("Duplicate chunk_id in candidate provenance output")
    if not set(unique_ids).issubset(provenance_ids):
        raise RuntimeError("Some frozen candidate chunks have no candidate provenance record")

    by_id = {str(row["chunk_id"]): row for row in candidate_provenance}
    blank = _blank_annotation()
    for chunk_id in new_chunk_ids:
        record = by_id[chunk_id]
        for field in ANNOTATION_FIELDS:
            if record.get(field) != blank[field]:
                raise RuntimeError(
                    f"New candidate provenance record is not blank: {chunk_id}; field={field}"
                )
    for chunk_id, existing in existing_lookup.items():
        record = by_id[chunk_id]
        for field in ANNOTATION_FIELDS:
            if field in existing and record.get(field) != existing.get(field):
                raise RuntimeError(
                    f"Existing annotation was not preserved: {chunk_id}; field={field}"
                )


def _display_path(path: Path, project_root: Path | None) -> Path:
    if project_root is None:
        return path
    try:
        return path.relative_to(project_root)
    except ValueError:
        return path


def prepare_candidate_provenance(
    frozen_pool_path: Path,
    unique_candidates_path: Path,
    candidate_provenance_path: Path,
    *,
    project_root: Path | None = None,
) -> CandidateProvenancePreparationStats:
    """Create deterministic unique candidates and merge the annotation dataset."""
    frozen_pool = read_jsonl(frozen_pool_path)
    unique_candidates, candidate_pairs = _deduplicate_candidates(frozen_pool)
    existing_rows, existing_lookup = _load_existing_annotations(candidate_provenance_path)
    candidate_provenance, orphan_ids, annotated, unannotated, new_count = (
        _merge_candidate_provenance(unique_candidates, existing_rows, existing_lookup)
    )
    new_chunk_ids = {
        str(row["chunk_id"]) for row in unique_candidates
        if row["chunk_id"] not in existing_lookup
    }
    _validate_outputs(
        unique_candidates, candidate_provenance, existing_lookup, new_chunk_ids,
    )

    write_jsonl(unique_candidates_path, unique_candidates)
    write_jsonl(candidate_provenance_path, candidate_provenance)

    # Re-read both files so validation also covers serialization.
    written_unique = read_jsonl(unique_candidates_path)
    written_provenance = read_jsonl(candidate_provenance_path)
    _validate_outputs(written_unique, written_provenance, existing_lookup, new_chunk_ids)
    if len(written_unique) != len(unique_candidates):
        raise RuntimeError("Unique candidate count changed during serialization")

    stats = CandidateProvenancePreparationStats(
        query_count=len(frozen_pool),
        candidate_pairs=candidate_pairs,
        unique_chunks=len(unique_candidates),
        duplicate_appearances_removed=candidate_pairs - len(unique_candidates),
        existing_annotated_preserved=annotated,
        existing_unannotated_preserved=unannotated,
        new_unannotated_created=new_count,
        candidate_provenance_records=len(candidate_provenance),
        orphan_records=len(orphan_ids),
    )
    print("Candidate provenance preparation")
    print("--------------------------------")
    print(f"Queries in frozen pool: {stats.query_count}")
    print(f"Candidate pairs: {stats.candidate_pairs}")
    print(f"Unique candidate chunks: {stats.unique_chunks}")
    print(f"Duplicate appearances removed: {stats.duplicate_appearances_removed}")
    print()
    print(f"Existing annotated chunks preserved: {stats.existing_annotated_preserved}")
    print(f"Existing unannotated chunks preserved: {stats.existing_unannotated_preserved}")
    print(f"New unannotated chunks created: {stats.new_unannotated_created}")
    if orphan_ids:
        print(f"WARNING: Existing orphan records preserved: {len(orphan_ids)}")
        print(f"Examples: {', '.join(sorted(orphan_ids)[:8])}")
    print()
    print(f"candidate_provenance records: {stats.candidate_provenance_records}")
    print()
    print("Output:")
    print(_display_path(unique_candidates_path, project_root))
    print(_display_path(candidate_provenance_path, project_root))
    print()
    print("Frozen candidate pool was NOT modified.")
    print("Retrieval was NOT executed.")
    return stats
