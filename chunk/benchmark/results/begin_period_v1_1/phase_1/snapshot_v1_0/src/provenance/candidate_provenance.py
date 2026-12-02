"""Prepare a deduplicated Gold Candidate Provenance annotation dataset."""

from __future__ import annotations

import json
import math
from copy import deepcopy
from collections import defaultdict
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


@dataclass(frozen=True)
class CandidateProvenanceBatchStats:
    source_files: int
    groups: int
    unannotated_chunks: int
    output_files: tuple[Path, ...]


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
    *,
    preserve_orphans: bool,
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
    if preserve_orphans:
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
        if chunk_id not in by_id:
            continue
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
    preserve_orphans: bool = True,
) -> CandidateProvenancePreparationStats:
    """Create deterministic unique candidates and merge the annotation dataset."""
    frozen_pool = read_jsonl(frozen_pool_path)
    unique_candidates, candidate_pairs = _deduplicate_candidates(frozen_pool)
    existing_rows, existing_lookup = _load_existing_annotations(candidate_provenance_path)
    candidate_provenance, orphan_ids, annotated, unannotated, new_count = (
        _merge_candidate_provenance(
            unique_candidates,
            existing_rows,
            existing_lookup,
            preserve_orphans=preserve_orphans,
        )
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
        action = "preserved" if preserve_orphans else "excluded from active output"
        print(f"WARNING: Existing orphan records {action}: {len(orphan_ids)}")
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


def _balanced_group_sizes(total: int, maximum: int) -> list[int]:
    group_count = max(1, math.ceil(total / maximum))
    base, remainder = divmod(total, group_count)
    return [base + (1 if index < remainder else 0) for index in range(group_count)]


def prepare_candidate_provenance_batches(
    candidate_provenance_path: Path,
    output_dir: Path,
    *,
    maximum_group_size: int = 20,
) -> CandidateProvenanceBatchStats:
    """Group only UNANNOTATED candidates by source report for human annotation."""
    if maximum_group_size < 1:
        raise ValueError("maximum_group_size must be positive")
    if output_dir.exists() and any(output_dir.iterdir()):
        raise FileExistsError(f"Refusing to overwrite non-empty batch directory: {output_dir}")

    rows = read_jsonl(candidate_provenance_path)
    seen: set[str] = set()
    grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for index, row in enumerate(rows, 1):
        chunk_id = row.get("chunk_id")
        if not isinstance(chunk_id, str) or not chunk_id:
            raise ValueError(f"Candidate provenance record {index} has invalid chunk_id")
        if chunk_id in seen:
            raise ValueError(f"Duplicate candidate provenance chunk_id: {chunk_id}")
        seen.add(chunk_id)
        if row.get("annotation_status") != "UNANNOTATED":
            continue
        source_file = row.get("source_file")
        if not isinstance(source_file, str) or not source_file:
            raise ValueError(f"UNANNOTATED candidate {chunk_id} has no source_file")
        grouped[source_file].append(row)

    output_dir.mkdir(parents=True, exist_ok=True)
    output_files: list[Path] = []
    group_total = 0
    for source_file in sorted(grouped):
        source_rows = grouped[source_file]
        sizes = _balanced_group_sizes(len(source_rows), maximum_group_size)
        cursor = 0
        lines: list[str] = []
        for group_number, size in enumerate(sizes, 1):
            group = source_rows[cursor:cursor + size]
            cursor += size
            group_total += 1
            lines.extend(
                [
                    "// ============================================================================",
                    f"// BEGIN GROUP {group_number:02d}",
                    f"// source_file: {source_file}",
                    f"// chunk_count: {len(group)}",
                    f"// first_chunk_id: {group[0]['chunk_id']}",
                    f"// last_chunk_id: {group[-1]['chunk_id']}",
                    "// ============================================================================",
                ]
            )
            lines.extend(
                json.dumps(row, ensure_ascii=False, separators=(",", ":"))
                for row in group
            )
            lines.extend(
                [
                    "// ============================================================================",
                    f"// END GROUP {group_number:02d} | chunk_count: {len(group)}",
                    "// ============================================================================",
                    "",
                ]
            )
        if cursor != len(source_rows):
            raise RuntimeError(f"Batch grouping lost candidates for {source_file}")
        stem = Path(source_file).stem
        output_path = output_dir / f"{stem}_candidate_provenance_groups.jsonl"
        output_path.write_text("\n".join(lines), encoding="utf-8", newline="\n")
        output_files.append(output_path)

    return CandidateProvenanceBatchStats(
        source_files=len(grouped),
        groups=group_total,
        unannotated_chunks=sum(len(values) for values in grouped.values()),
        output_files=tuple(output_files),
    )


def validate_candidate_provenance_batches(
    candidate_provenance_path: Path,
    output_dir: Path,
) -> CandidateProvenanceBatchStats:
    """Verify that batch files copy every UNANNOTATED record exactly once."""
    source_rows = read_jsonl(candidate_provenance_path)
    expected = {
        str(row["chunk_id"]): row
        for row in source_rows
        if row.get("annotation_status") == "UNANNOTATED"
    }
    files = tuple(sorted(output_dir.glob("*_candidate_provenance_groups.jsonl")))
    actual: dict[str, dict[str, Any]] = {}
    group_count = 0
    source_files: set[str] = set()

    for path in files:
        open_group: int | None = None
        declared_count: int | None = None
        records_in_group = 0
        for line_number, raw_line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            line = raw_line.strip()
            if not line:
                continue
            if line.startswith("// BEGIN GROUP "):
                if open_group is not None:
                    raise ValueError(f"Nested group in {path}:{line_number}")
                open_group = int(line.rsplit(" ", 1)[1])
                declared_count = None
                records_in_group = 0
                group_count += 1
                continue
            if line.startswith("// source_file: "):
                source_files.add(line.removeprefix("// source_file: "))
                continue
            if line.startswith("// chunk_count: "):
                declared_count = int(line.removeprefix("// chunk_count: "))
                continue
            if line.startswith("// END GROUP "):
                if open_group is None or declared_count != records_in_group:
                    raise ValueError(f"Invalid group boundary/count in {path}:{line_number}")
                open_group = None
                declared_count = None
                continue
            if line.startswith("//"):
                continue
            if open_group is None:
                raise ValueError(f"Candidate outside group in {path}:{line_number}")
            row = json.loads(line)
            chunk_id = row.get("chunk_id")
            if not isinstance(chunk_id, str) or chunk_id in actual:
                raise ValueError(f"Invalid or duplicate batch chunk_id: {chunk_id}")
            if expected.get(chunk_id) != row:
                raise ValueError(f"Batch content differs from source: {chunk_id}")
            actual[chunk_id] = row
            records_in_group += 1
        if open_group is not None:
            raise ValueError(f"Unclosed group in {path}")

    if set(actual) != set(expected):
        missing = sorted(set(expected) - set(actual))
        extra = sorted(set(actual) - set(expected))
        raise ValueError(f"Batch coverage mismatch; missing={missing[:8]}, extra={extra[:8]}")
    return CandidateProvenanceBatchStats(
        source_files=len(source_files),
        groups=group_count,
        unannotated_chunks=len(actual),
        output_files=files,
    )
