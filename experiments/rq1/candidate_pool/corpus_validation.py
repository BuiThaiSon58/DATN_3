"""Validation and manifest creation for the immutable RQ1a chunk corpus."""

from __future__ import annotations

from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

from experiments.rq1.candidate_pool.common import (
    JsonObject,
    Issue,
    atomic_write_json,
    duplicate_values,
    issue,
    read_json_records,
    sha256_file,
)


ALLOWED_COMPANIES = frozenset({"FPT", "HPG", "VNM"})
ALLOWED_SCOPES = frozenset({"CONSOLIDATED", "SEPARATE"})
ALLOWED_STATEMENT_TYPES = frozenset(
    {
        "BALANCE_SHEET",
        "INCOME_STATEMENT",
        "CASH_FLOW",
        "NOTES",
        "REVIEW_REPORT",
        "MANAGEMENT_REPORT",
        "TABLE_OF_CONTENTS",
        "CORPORATE_INFORMATION",
    }
)


def _document_map(documents: list[JsonObject], errors: list[Issue]) -> dict[str, JsonObject]:
    ids = [row.get("document_id") for row in documents if isinstance(row.get("document_id"), str)]
    for document_id in duplicate_values(ids):
        errors.append(issue("Duplicate document_id.", document_id=document_id))
    result: dict[str, JsonObject] = {}
    for index, row in enumerate(documents):
        document_id = row.get("document_id")
        if not isinstance(document_id, str) or not document_id:
            errors.append(issue("Document has no valid document_id.", document_index=index))
            continue
        source_file = row.get("source_file")
        if not isinstance(source_file, str) or not source_file:
            errors.append(issue("Document has no valid source_file.", document_id=document_id))
        if row.get("company") not in ALLOWED_COMPANIES:
            errors.append(issue("Invalid document company.", document_id=document_id, value=row.get("company")))
        if row.get("scope") not in ALLOWED_SCOPES:
            errors.append(issue("Invalid document scope.", document_id=document_id, value=row.get("scope")))
        reporting_period = row.get("reporting_period")
        if not isinstance(reporting_period, str) or not reporting_period:
            errors.append(issue("Invalid document reporting_period.", document_id=document_id))
        result[document_id] = row
    return result


def validate_corpus(
    chunks: list[JsonObject],
    documents: list[JsonObject],
    parse_errors: list[Issue],
) -> JsonObject:
    """Validate corpus identity, content, references, and basic machine metadata."""
    errors: list[Issue] = []
    warnings: list[Issue] = []
    document_by_id = _document_map(documents, errors)

    chunk_ids: list[str] = []
    evidence_ids: list[str] = []
    chunks_by_document: Counter[str] = Counter()
    text_locations: dict[str, list[str]] = defaultdict(list)
    chunk_types: Counter[str] = Counter()
    statement_types: Counter[str] = Counter()

    for index, chunk in enumerate(chunks):
        chunk_id = chunk.get("chunk_id")
        evidence_id = chunk.get("evidence_id")
        identifier = chunk_id if isinstance(chunk_id, str) and chunk_id else evidence_id
        if not isinstance(identifier, str) or not identifier:
            errors.append(issue("Chunk has neither a valid chunk_id nor evidence_id.", chunk_index=index))
            continue
        if isinstance(chunk_id, str) and chunk_id:
            chunk_ids.append(chunk_id)
        if evidence_id is not None:
            if isinstance(evidence_id, str) and evidence_id:
                evidence_ids.append(evidence_id)
            else:
                errors.append(issue("evidence_id must be a non-empty string when present.", chunk_id=identifier))

        text = chunk.get("text")
        if not isinstance(text, str) or not text.strip():
            errors.append(issue("Chunk text is empty or invalid.", chunk_id=identifier))
        else:
            text_locations[text].append(identifier)

        document_id = chunk.get("document_id")
        if not isinstance(document_id, str) or not document_id:
            errors.append(issue("Chunk has no valid document_id.", chunk_id=identifier))
            continue
        chunks_by_document[document_id] += 1
        document = document_by_id.get(document_id)
        if document is None:
            errors.append(issue("Chunk references unknown document_id.", chunk_id=identifier, document_id=document_id))
        else:
            source_file = chunk.get("source_file")
            if source_file is not None and source_file != document.get("source_file"):
                errors.append(
                    issue(
                        "Chunk source_file conflicts with document metadata.",
                        chunk_id=identifier,
                        document_id=document_id,
                        chunk_source_file=source_file,
                        document_source_file=document.get("source_file"),
                    )
                )

        chunk_type = chunk.get("chunk_type")
        chunk_types[str(chunk_type)] += 1
        metadata = chunk.get("document_metadata")
        if metadata is not None:
            if not isinstance(metadata, dict):
                errors.append(issue("document_metadata must be an object when present.", chunk_id=identifier))
            else:
                company = metadata.get("company")
                scope = metadata.get("scope")
                reporting_period = metadata.get("reporting_period")
                if company not in ALLOWED_COMPANIES:
                    errors.append(issue("Invalid machine company.", chunk_id=identifier, value=company))
                if scope not in ALLOWED_SCOPES:
                    errors.append(issue("Invalid machine scope.", chunk_id=identifier, value=scope))
                if not isinstance(reporting_period, str) or not reporting_period:
                    errors.append(issue("Invalid machine reporting_period.", chunk_id=identifier))
                if document is not None:
                    for field in ("company", "scope", "reporting_period"):
                        if metadata.get(field) != document.get(field):
                            errors.append(
                                issue(
                                    "Chunk machine metadata conflicts with document metadata.",
                                    chunk_id=identifier,
                                    field=f"document_metadata.{field}",
                                    chunk_value=metadata.get(field),
                                    document_value=document.get(field),
                                )
                            )

        context = chunk.get("context")
        if context is not None:
            if not isinstance(context, dict):
                errors.append(issue("context must be an object when present.", chunk_id=identifier))
            else:
                statement_type = context.get("statement_type")
                statement_types[str(statement_type)] += 1
                if statement_type is not None and statement_type not in ALLOWED_STATEMENT_TYPES:
                    errors.append(
                        issue("Invalid machine statement_type.", chunk_id=identifier, value=statement_type)
                    )

    duplicate_chunk_ids = duplicate_values(chunk_ids)
    duplicate_evidence_ids = duplicate_values(evidence_ids)
    for value in duplicate_chunk_ids:
        errors.append(issue("Duplicate chunk_id.", chunk_id=value))
    for value in duplicate_evidence_ids:
        errors.append(issue("Duplicate evidence_id.", evidence_id=value))

    documents_without_chunks = sorted(set(document_by_id) - set(chunks_by_document))
    for document_id in documents_without_chunks:
        errors.append(issue("Document metadata has no chunks.", document_id=document_id))

    duplicate_text_groups = [
        {"chunk_ids": ids, "occurrences": len(ids)}
        for _, ids in text_locations.items()
        if len(ids) > 1
    ]
    duplicate_text_groups.sort(key=lambda row: (-row["occurrences"], row["chunk_ids"][0]))
    if duplicate_text_groups:
        warnings.append(
            issue(
                "Exact duplicate chunk text detected.",
                duplicate_group_count=len(duplicate_text_groups),
                duplicate_chunk_instances=sum(row["occurrences"] for row in duplicate_text_groups),
            )
        )

    status = "PASS" if not parse_errors and not errors else "FAIL"
    return {
        "status": status,
        "document_count": len(documents),
        "chunk_count": len(chunks),
        "parse_errors": parse_errors,
        "errors": errors,
        "warnings": warnings,
        "duplicate_chunk_ids": duplicate_chunk_ids,
        "duplicate_evidence_ids": duplicate_evidence_ids,
        "exact_duplicate_text_group_count": len(duplicate_text_groups),
        "exact_duplicate_text_groups": duplicate_text_groups,
        "documents_without_chunks": documents_without_chunks,
        "counts": {
            "chunks_per_document": dict(sorted(chunks_by_document.items())),
            "chunk_type": dict(sorted(chunk_types.items())),
            "machine_statement_type": dict(sorted(statement_types.items())),
        },
        "validation_policy": {
            "machine_provenance_used_for_bm25_scoring": False,
            "duplicate_text_is_warning_only": True,
            "corpus_mutated": False,
        },
    }


def validate_and_freeze_corpus(
    corpus_path: Path,
    documents_path: Path,
    query_path: Path,
    report_path: Path,
    manifest_path: Path,
    *,
    candidate_depth: int = 30,
    evaluation_cutoffs: tuple[int, ...] = (5, 10, 20),
) -> JsonObject:
    """Validate active corpus and write a frozen RQ1a manifest only on PASS."""
    chunks, chunk_parse_errors = read_json_records(corpus_path)
    documents, document_parse_errors = read_json_records(documents_path)
    queries, query_parse_errors = read_json_records(query_path)
    parse_errors = chunk_parse_errors + document_parse_errors
    report = validate_corpus(chunks, documents, parse_errors)
    if query_parse_errors or len(queries) != 87:
        report["errors"].append(
            issue(
                "Frozen query file must parse to exactly 87 records.",
                query_parse_errors=query_parse_errors,
                query_count=len(queries),
            )
        )
        report["status"] = "FAIL"
    report["corpus_path"] = str(corpus_path)
    report["documents_path"] = str(documents_path)
    report["corpus_sha256"] = sha256_file(corpus_path) if corpus_path.exists() else None
    report["documents_sha256"] = sha256_file(documents_path) if documents_path.exists() else None
    report["manifest_written"] = False

    if report["status"] == "PASS":
        manifest: JsonObject = {
            "status": "FROZEN",
            "corpus_path": str(corpus_path),
            "documents_path": str(documents_path),
            "document_count": len(documents),
            "chunk_count": len(chunks),
            "corpus_sha256": sha256_file(corpus_path),
            "documents_sha256": sha256_file(documents_path),
            "query_file": str(query_path),
            "query_count": len(queries),
            "query_sha256": sha256_file(query_path),
            "candidate_generation": "BM25",
            "candidate_depth": candidate_depth,
            "evaluation_cutoffs": list(evaluation_cutoffs),
            "bm25": {
                "implementation": "src.retrieval.indexer.BM25Index",
                "k1": 1.5,
                "b": 0.75,
                "tokenizer": "fold_vietnamese + casefold + regex [a-z0-9]+",
                "searchable_chunk_fields": ["text", "context.row_label", "context.table_title", "context.section"],
                "query_fields": ["query_id", "query"],
                "provenance_used_in_scoring": False,
            },
        }
        atomic_write_json(manifest_path, manifest)
        report["manifest_written"] = True
        report["manifest_path"] = str(manifest_path)
        report["manifest_sha256"] = sha256_file(manifest_path)

    atomic_write_json(report_path, report)
    return report
