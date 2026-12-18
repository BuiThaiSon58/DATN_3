"""Final BM25 Top-30 generation and immutable candidate-pool audit for RQ1a."""

from __future__ import annotations

from collections import Counter
from pathlib import Path
from typing import Any

from src.provenance.query_provenance import extract_query_provenance
from src.retrieval.indexer import BM25Index
from src.retrieval.retriever import retrieve
from experiments.rq1.candidate_pool.common import (
    JsonObject,
    Issue,
    atomic_write_json,
    atomic_write_jsonl,
    duplicate_values,
    is_finite_number,
    issue,
    query_fingerprint,
    read_json_records,
    sha256_file,
)


def _load_json_object(path: Path) -> JsonObject:
    import json

    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError(f"Expected JSON object in {path}")
    return value


def _verify_frozen_inputs(
    query_path: Path,
    corpus_path: Path,
    corpus_manifest_path: Path,
    candidate_depth: int,
) -> tuple[list[JsonObject], list[JsonObject], JsonObject]:
    manifest = _load_json_object(corpus_manifest_path)
    if manifest.get("status") != "FROZEN":
        raise ValueError("Final corpus manifest is not FROZEN.")
    expected = {
        "query_sha256": sha256_file(query_path),
        "corpus_sha256": sha256_file(corpus_path),
        "candidate_depth": candidate_depth,
    }
    for field, value in expected.items():
        if manifest.get(field) != value:
            raise ValueError(
                f"Frozen manifest mismatch for {field}: expected {manifest.get(field)!r}, got {value!r}."
            )
    queries, query_errors = read_json_records(query_path)
    chunks, chunk_errors = read_json_records(corpus_path)
    if query_errors or chunk_errors:
        raise ValueError(f"Cannot parse frozen input: query_errors={query_errors}, chunk_errors={chunk_errors}")
    if len(queries) != 87:
        raise ValueError(f"Expected 87 frozen queries, got {len(queries)}.")
    if len(chunks) < candidate_depth:
        raise ValueError(f"Corpus has only {len(chunks)} chunks; cannot retrieve Top-{candidate_depth}.")
    return queries, chunks, manifest


def run_bm25(
    query_path: Path,
    corpus_path: Path,
    corpus_manifest_path: Path,
    output_path: Path,
    *,
    top_k: int = 30,
    k1: float = 1.5,
    b: float = 0.75,
) -> JsonObject:
    """Rebuild BM25 in memory and retrieve one uniform Top-k pool."""
    if output_path.exists():
        raise ValueError(
            f"Candidate output already exists; refusing to overwrite frozen pool: {output_path}"
        )
    if top_k <= 0:
        raise ValueError("top_k must be positive.")
    if k1 <= 0 or not 0 <= b <= 1:
        raise ValueError("BM25 requires k1 > 0 and 0 <= b <= 1.")
    queries, chunks, manifest = _verify_frozen_inputs(
        query_path, corpus_path, corpus_manifest_path, top_k
    )
    manifest_bm25 = manifest.get("bm25")
    if not isinstance(manifest_bm25, dict):
        raise ValueError("Frozen corpus manifest has no BM25 configuration.")
    if manifest_bm25.get("k1") != k1 or manifest_bm25.get("b") != b:
        raise ValueError("Requested BM25 k1/b differ from the frozen manifest.")

    index = BM25Index(chunks, k1=k1, b=b)
    companies = {
        str(metadata.get("company"))
        for chunk in chunks
        if isinstance((metadata := chunk.get("document_metadata")), dict)
        and metadata.get("company")
    }
    output: list[JsonObject] = []
    for query_row in queries:
        query_id = query_row["query_id"]
        query_text = query_row["query"]
        if not isinstance(query_id, str) or not isinstance(query_text, str):
            raise ValueError("Frozen query rows must expose string query_id and query fields.")

        # Only the human question is scored. Query provenance is extracted after
        # retrieval and is stored solely for compatibility/audit.
        candidates = retrieve(index, query_text, top_k)
        output.append(
            {
                "query_id": query_id,
                "query": query_text,
                "query_provenance": extract_query_provenance(query_text, companies),
                "candidates": candidates,
            }
        )

    atomic_write_jsonl(output_path, output)
    return {
        "query_count": len(output),
        "candidate_depth": top_k,
        "total_candidate_entries": sum(len(row["candidates"]) for row in output),
        "corpus_chunk_count": len(chunks),
        "output_path": str(output_path),
        "output_sha256": sha256_file(output_path),
        "bm25": {
            "implementation": "src.retrieval.indexer.BM25Index",
            "k1": k1,
            "b": b,
            "query_fields": ["query_id", "query"],
            "stored_score": "BM25 score normalized by the maximum score within each query Top-k",
            "provenance_used_in_scoring": False,
        },
    }


def audit_candidates(
    candidate_path: Path,
    query_path: Path,
    corpus_path: Path,
    corpus_manifest_path: Path,
    report_path: Path,
    candidate_manifest_path: Path,
    *,
    top_k: int = 30,
) -> JsonObject:
    """Audit final BM25 rankings and freeze their checksums only on PASS."""
    queries, query_errors = read_json_records(query_path)
    chunks, chunk_errors = read_json_records(corpus_path)
    rankings, ranking_errors = read_json_records(candidate_path)
    parse_errors = query_errors + chunk_errors + ranking_errors
    errors: list[Issue] = []
    warnings: list[Issue] = []

    corpus_manifest = _load_json_object(corpus_manifest_path)
    if corpus_manifest.get("status") != "FROZEN":
        errors.append(issue("Corpus manifest is not frozen."))
    if corpus_manifest.get("query_sha256") != sha256_file(query_path):
        errors.append(issue("Query checksum differs from frozen corpus manifest."))
    if corpus_manifest.get("corpus_sha256") != sha256_file(corpus_path):
        errors.append(issue("Corpus checksum differs from frozen corpus manifest."))

    expected_query_ids = [row.get("query_id") for row in queries]
    ranking_query_ids = [row.get("query_id") for row in rankings]
    duplicate_query_ids = duplicate_values(
        value for value in ranking_query_ids if isinstance(value, str)
    )
    missing_query_ids = sorted(set(expected_query_ids) - set(ranking_query_ids))
    unexpected_query_ids = sorted(set(ranking_query_ids) - set(expected_query_ids))
    if ranking_query_ids != expected_query_ids:
        errors.append(issue("Candidate query records do not match frozen query order."))

    chunks_by_id = {
        str(chunk.get("chunk_id") or chunk.get("evidence_id")): chunk
        for chunk in chunks
        if chunk.get("chunk_id") or chunk.get("evidence_id")
    }
    query_by_id = {
        str(row["query_id"]): row for row in queries if isinstance(row.get("query_id"), str)
    }
    short_queries: list[JsonObject] = []
    total_candidates = 0
    zero_score_candidates = 0

    for row in rankings:
        query_id = row.get("query_id")
        if not isinstance(query_id, str):
            errors.append(issue("Candidate query_id must be a string."))
            continue
        expected_query = query_by_id.get(query_id)
        if expected_query is not None and row.get("query") != expected_query.get("query"):
            errors.append(issue("Candidate query text differs from frozen query.", query_id=query_id))
        if not isinstance(row.get("query_provenance"), dict):
            errors.append(issue("query_provenance must be an object.", query_id=query_id))
        candidates = row.get("candidates")
        if not isinstance(candidates, list):
            errors.append(issue("candidates must be a list.", query_id=query_id))
            continue
        total_candidates += len(candidates)
        if len(candidates) != top_k:
            short_queries.append({"query_id": query_id, "candidate_count": len(candidates)})
            errors.append(issue(f"Query must contain exactly {top_k} candidates.", query_id=query_id))

        ranks = [candidate.get("rank") for candidate in candidates if isinstance(candidate, dict)]
        if ranks != list(range(1, len(candidates) + 1)):
            errors.append(issue("Candidate ranks must be contiguous from 1.", query_id=query_id))
        ids: list[str] = []
        previous_score: float | None = None
        for candidate in candidates:
            if not isinstance(candidate, dict):
                errors.append(issue("Candidate must be an object.", query_id=query_id))
                continue
            chunk_id = candidate.get("chunk_id") or candidate.get("evidence_id")
            if not isinstance(chunk_id, str) or not chunk_id:
                errors.append(issue("Candidate has no valid chunk/evidence ID.", query_id=query_id))
            else:
                ids.append(chunk_id)
                source_chunk = chunks_by_id.get(chunk_id)
                if source_chunk is None:
                    errors.append(issue("Candidate ID is absent from final corpus.", query_id=query_id, chunk_id=chunk_id))
                else:
                    for field in ("document_id", "source_file", "chunk_type", "text", "context", "document_metadata"):
                        if candidate.get(field) != source_chunk.get(field):
                            errors.append(
                                issue(
                                    "Candidate content differs from final corpus.",
                                    query_id=query_id,
                                    chunk_id=chunk_id,
                                    field=field,
                                )
                            )
            score = candidate.get("base_score")
            if not is_finite_number(score):
                errors.append(issue("base_score must be finite.", query_id=query_id, chunk_id=chunk_id))
                continue
            lexical_score = candidate.get("lexical_score")
            if not is_finite_number(lexical_score) or float(lexical_score) != float(score):
                errors.append(
                    issue(
                        "lexical_score must be finite and equal base_score.",
                        query_id=query_id,
                        chunk_id=chunk_id,
                    )
                )
            numeric_score = float(score)
            if numeric_score == 0:
                zero_score_candidates += 1
            if previous_score is not None and numeric_score > previous_score:
                errors.append(issue("Candidates are not sorted by descending score.", query_id=query_id))
            previous_score = numeric_score
        duplicate_candidate_ids = duplicate_values(ids)
        if duplicate_candidate_ids:
            errors.append(
                issue("Duplicate candidates within query.", query_id=query_id, chunk_ids=duplicate_candidate_ids)
            )

    if zero_score_candidates:
        warnings.append(
            issue("Some Top-k candidates have zero BM25 score.", count=zero_score_candidates)
        )
    status = "PASS" if not parse_errors and not errors and not duplicate_query_ids and not missing_query_ids and not unexpected_query_ids else "FAIL"
    report: JsonObject = {
        "status": status,
        "query_count": len(rankings),
        "expected_query_count": len(queries),
        "candidate_depth": top_k,
        "total_candidate_entries": total_candidates,
        "expected_candidate_entries": len(queries) * top_k,
        "parse_errors": parse_errors,
        "errors": errors,
        "warnings": warnings,
        "duplicate_query_ids": duplicate_query_ids,
        "missing_query_ids": missing_query_ids,
        "unexpected_query_ids": unexpected_query_ids,
        "queries_with_fewer_than_depth": short_queries,
        "zero_score_candidate_count": zero_score_candidates,
        "candidate_manifest_written": False,
    }
    if status == "PASS":
        candidate_manifest: JsonObject = {
            "schema_version": "1.0",
            "state": "LOCKED",
            "status": "FROZEN",
            "retrieval": "bm25-v1",
            "top_n": top_k,
            "query_count": len(rankings),
            "candidate_depth": top_k,
            "total_candidate_entries": total_candidates,
            "chunk_count": len(chunks),
            "query_fingerprint": query_fingerprint(queries),
            "candidate_file": str(candidate_path),
            "candidate_file_sha256": sha256_file(candidate_path),
            "output_sha256": sha256_file(candidate_path),
            "query_file": str(query_path),
            "query_file_sha256": sha256_file(query_path),
            "corpus_file": str(corpus_path),
            "corpus_sha256": sha256_file(corpus_path),
            "retriever": "BM25",
            "bm25": corpus_manifest.get("bm25"),
        }
        atomic_write_json(candidate_manifest_path, candidate_manifest)
        report["candidate_manifest_written"] = True
        report["candidate_manifest_path"] = str(candidate_manifest_path)
        report["candidate_manifest_sha256"] = sha256_file(candidate_manifest_path)
    atomic_write_json(report_path, report)
    return report
