"""Orchestrate corpus loading/building, query parsing, and base retrieval."""

from __future__ import annotations

import logging
import hashlib
import json
import shutil
import tempfile
from pathlib import Path
from typing import Any

import config
from src.chunking.pipeline import run_pipeline
from src.provenance.query_provenance import extract_query_provenance
from src.retrieval.indexer import BM25Index
from src.retrieval.retriever import retrieve
from src.schemas.models import PipelineConfig
from src.utils.io import read_jsonl, write_jsonl


RETRIEVAL_VERSION = "bm25-v1"


def _build_chunks() -> None:
    config.CHUNK_DIR.mkdir(parents=True, exist_ok=True)
    pipeline_config = PipelineConfig(
        ocr_enabled=True,
        ocr_dpi=config.OCR_DPI,
        ocr_languages=config.OCR_LANGUAGES,
        tesseract_cmd=config.TESSERACT_CMD,
        tessdata_dir=str(config.TESSDATA_DIR),
    )
    with tempfile.TemporaryDirectory(prefix="build-", dir=config.CHUNK_DIR) as temporary:
        build_dir = Path(temporary)
        run_pipeline(config.PDF_DIR, build_dir, pipeline_config, config.METADATA_FILE)
        built = build_dir / "chunks_clean.jsonl"
        if not built.exists():
            raise RuntimeError(f"Chunk builder did not create {built}")
        shutil.copyfile(built, config.CHUNK_FILE)


def _load_chunks() -> list[dict[str, Any]]:
    if config.REBUILD_CHUNKS or not config.CHUNK_FILE.exists():
        _build_chunks()
    chunks = read_jsonl(config.CHUNK_FILE)
    if not chunks:
        raise ValueError(f"Chunk corpus is empty: {config.CHUNK_FILE}")
    return chunks


def _load_queries(path: Path) -> list[dict[str, str]]:
    rows = read_jsonl(path)
    queries: list[dict[str, str]] = []
    seen: set[str] = set()
    for index, row in enumerate(rows, 1):
        query_id = row.get("query_id")
        query = row.get("query")
        if not isinstance(query_id, str) or not query_id.strip():
            raise ValueError(f"Query row {index} has no valid query_id")
        if query_id in seen:
            raise ValueError(f"Duplicate query_id: {query_id}")
        if not isinstance(query, str) or not query.strip():
            raise ValueError(f"Query {query_id} has no text")
        seen.add(query_id)
        queries.append({"query_id": query_id, "query": query})
    return queries


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _query_fingerprint(queries: list[dict[str, str]]) -> str:
    """Hash only retrieval-owned query fields; human Gold fields are excluded."""
    payload = json.dumps(
        [{"query_id": row["query_id"], "query": row["query"]} for row in queries],
        ensure_ascii=False, sort_keys=True, separators=(",", ":"),
    ).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def _expected_lock(chunks: list[dict[str, Any]], queries: list[dict[str, str]]) -> dict[str, Any]:
    return {
        "schema_version": "1.0",
        "state": "LOCKED",
        "retrieval": RETRIEVAL_VERSION,
        "top_n": config.TOP_N,
        "query_count": len(queries),
        "chunk_count": len(chunks),
        "query_fingerprint": _query_fingerprint(queries),
        "corpus_sha256": _sha256(config.CHUNK_FILE),
    }


def _load_locked_pool(
    chunks: list[dict[str, Any]], queries: list[dict[str, str]],
) -> list[dict[str, Any]] | None:
    output_exists = config.OUTPUT_FILE.exists()
    lock_exists = config.CANDIDATE_LOCK_FILE.exists()
    if not lock_exists:
        return None
    if not output_exists:
        raise RuntimeError("Candidate lock exists but candidate pool is missing")
    lock = json.loads(config.CANDIDATE_LOCK_FILE.read_text(encoding="utf-8"))
    expected = _expected_lock(chunks, queries)
    for field, value in expected.items():
        if lock.get(field) != value:
            raise RuntimeError(
                f"Candidate pool is locked but {field} changed; refusing to retrieve again"
            )
    if lock.get("output_sha256") != _sha256(config.OUTPUT_FILE):
        raise RuntimeError("Locked candidate pool content no longer matches its fingerprint")
    pool = read_jsonl(config.OUTPUT_FILE)
    expected_queries = [(row["query_id"], row["query"]) for row in queries]
    actual_queries = [(row.get("query_id"), row.get("query")) for row in pool]
    if actual_queries != expected_queries:
        raise RuntimeError("Locked candidate pool does not match the current query list")
    return pool


def _write_lock(chunks: list[dict[str, Any]], queries: list[dict[str, str]]) -> None:
    lock = _expected_lock(chunks, queries)
    lock["output_sha256"] = _sha256(config.OUTPUT_FILE)
    config.CANDIDATE_LOCK_FILE.parent.mkdir(parents=True, exist_ok=True)
    config.CANDIDATE_LOCK_FILE.write_text(
        json.dumps(lock, ensure_ascii=False, indent=2) + "\n", encoding="utf-8",
    )


def run() -> None:
    logging.basicConfig(level=logging.WARNING, format="%(levelname)s: %(message)s")
    chunks = _load_chunks()
    queries = _load_queries(config.QUERY_FILE)
    documents = {str(row.get("document_id")) for row in chunks if row.get("document_id")}
    companies = {
        str(metadata.get("company"))
        for row in chunks
        if isinstance((metadata := row.get("document_metadata")), dict) and metadata.get("company")
    }
    print(f"Loaded {len(documents)} financial reports")
    print(f"Loaded {len(chunks):,} chunks")
    print(f"Loaded {len(queries)} queries")
    print(f"Retrieval Top-N: {config.TOP_N}")
    print()

    if config.CANDIDATE_POOL_BUILD_ONCE:
        locked_pool = _load_locked_pool(chunks, queries)
        if locked_pool is not None:
            print(f"Loaded locked candidate pool: {len(locked_pool)} queries")
            print("No retrieval was executed")
            print()
            print("Candidate pool:")
            print(config.OUTPUT_FILE.relative_to(config.PROJECT_ROOT))
            return

    index = BM25Index(chunks)

    output: list[dict[str, Any]] = []
    for row in queries:
        provenance = extract_query_provenance(row["query"], companies)
        candidates = retrieve(index, row["query"], config.TOP_N)
        output.append({
            "query_id": row["query_id"],
            "query": row["query"],
            "query_provenance": provenance,
            "candidates": candidates,
        })
        print(f"Processed {row['query_id']}: {len(candidates)} candidates")

    write_jsonl(config.OUTPUT_FILE, output)
    if config.CANDIDATE_POOL_BUILD_ONCE:
        _write_lock(chunks, queries)
    print()
    print("Saved:")
    print(config.OUTPUT_FILE.relative_to(config.PROJECT_ROOT))
    if config.CANDIDATE_POOL_BUILD_ONCE:
        print("Locked:")
        print(config.CANDIDATE_LOCK_FILE.relative_to(config.PROJECT_ROOT))
