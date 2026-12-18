"""Orchestrate the frozen retrieval pool and optional provenance stages."""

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
from experiments.rq1.metrics import evaluate_rankings
from src.retrieval.hard_filter import run_hard_filtering
from experiments.rq1.annotation.candidate_provenance import (
    prepare_candidate_provenance,
    prepare_candidate_provenance_batches,
)
from src.provenance.query_provenance import extract_query_provenance
from src.retrieval.indexer import BM25Index
from src.retrieval.retriever import retrieve
from experiments.rq1.candidate_pool.gold_evidence import build_gold_evidence
from src.schemas.models import PipelineConfig
from src.retrieval.soft_reranker import run_soft_reranking
from src.utils.io import read_jsonl, write_jsonl
from src.utils.provenance_matching import GoldProvenanceUnavailableError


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


def _load_queries(path: Path) -> list[dict[str, Any]]:
    rows = read_jsonl(path)
    queries: list[dict[str, Any]] = []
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
        queries.append(dict(row))
    return queries


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _query_fingerprint(queries: list[dict[str, Any]]) -> str:
    """Hash only retrieval-owned query fields; human Gold fields are excluded."""
    payload = json.dumps(
        [{"query_id": row["query_id"], "query": row["query"]} for row in queries],
        ensure_ascii=False, sort_keys=True, separators=(",", ":"),
    ).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def _expected_lock(chunks: list[dict[str, Any]], queries: list[dict[str, Any]]) -> dict[str, Any]:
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
    chunks: list[dict[str, Any]], queries: list[dict[str, Any]],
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
    _validate_frozen_pool(pool)
    return pool


def _load_pinned_frozen_pool(
    queries: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """Load the frozen pool for downstream stages without chunking or retrieval."""
    if _sha256(config.OUTPUT_FILE) != config.FROZEN_POOL_SHA256:
        raise RuntimeError(
            "Frozen candidate pool SHA-256 changed; refusing to continue"
        )
    if _sha256(config.CANDIDATE_LOCK_FILE) != config.FROZEN_LOCK_SHA256:
        raise RuntimeError(
            "Frozen candidate lock SHA-256 changed; refusing to continue"
        )

    pool = read_jsonl(config.OUTPUT_FILE)
    _validate_frozen_pool(pool)
    expected_queries = [(row["query_id"], row["query"]) for row in queries]
    actual_queries = [(row.get("query_id"), row.get("query")) for row in pool]
    if actual_queries != expected_queries:
        raise RuntimeError(
            "Frozen candidate pool does not match the current query list"
        )
    return pool


def _write_lock(chunks: list[dict[str, Any]], queries: list[dict[str, Any]]) -> None:
    lock = _expected_lock(chunks, queries)
    lock["output_sha256"] = _sha256(config.OUTPUT_FILE)
    config.CANDIDATE_LOCK_FILE.parent.mkdir(parents=True, exist_ok=True)
    config.CANDIDATE_LOCK_FILE.write_text(
        json.dumps(lock, ensure_ascii=False, indent=2) + "\n", encoding="utf-8",
    )


def _validate_frozen_pool(pool: list[dict[str, Any]]) -> None:
    """Verify candidate counts and immutable BM25 audit fields."""
    seen_queries: set[str] = set()
    for row in pool:
        query_id = row.get("query_id")
        if not isinstance(query_id, str) or query_id in seen_queries:
            raise RuntimeError(f"Invalid or duplicate query_id in frozen pool: {query_id}")
        seen_queries.add(query_id)
        candidates = row.get("candidates")
        if not isinstance(candidates, list) or len(candidates) != config.TOP_N:
            raise RuntimeError(
                f"Frozen query {query_id} must contain exactly {config.TOP_N} candidates"
            )
        expected_ranks = list(range(1, len(candidates) + 1))
        actual_ranks = [candidate.get("rank") for candidate in candidates]
        if actual_ranks != expected_ranks:
            raise RuntimeError(f"Frozen BM25 ranks changed for query_id={query_id}")
        chunk_ids = [candidate.get("chunk_id") for candidate in candidates]
        if any(not isinstance(chunk_id, str) or not chunk_id for chunk_id in chunk_ids):
            raise RuntimeError(f"Frozen query {query_id} has an invalid chunk_id")
        if len(chunk_ids) != len(set(chunk_ids)):
            raise RuntimeError(f"Frozen query {query_id} contains duplicate chunk_id values")
        if any(not isinstance(candidate.get("base_score"), (int, float)) for candidate in candidates):
            raise RuntimeError(f"Frozen query {query_id} has an invalid base_score")


def _field_match_map(rows: list[dict[str, Any]]) -> dict[tuple[str, str], dict[str, float]]:
    matches: dict[tuple[str, str], dict[str, float]] = {}
    for query_row in rows:
        query_id = str(query_row["query_id"])
        candidates = list(query_row.get("ranking") or []) + list(
            query_row.get("filtered_candidates") or []
        )
        for candidate in candidates:
            key = query_id, str(candidate["chunk_id"])
            matches[key] = candidate["field_matches"]
    return matches


def _display_path(path: Path) -> Path:
    try:
        return path.relative_to(config.PROJECT_ROOT)
    except ValueError:
        return path


def _run_provenance_stages(
    queries: list[dict[str, Any]], frozen_pool: list[dict[str, Any]],
    output: Path | None = None,
) -> str:
    modes = tuple(config.RERANK_PROVENANCE_MODES)
    if any(mode not in {"gold", "extracted"} for mode in modes):
        raise ValueError(f"Invalid RERANK_PROVENANCE_MODES: {modes}")

    hard_paths = {
        "gold": config.HARD_GOLD_OUTPUT,
        "extracted": config.HARD_EXTRACTED_OUTPUT,
    }
    soft_paths = {
        "gold": config.SOFT_GOLD_OUTPUT,
        "extracted": config.SOFT_EXTRACTED_OUTPUT,
    }
    if output is not None:
        hard_paths = {mode: output / path.name for mode, path in hard_paths.items()}
        soft_paths = {mode: output / path.name for mode, path in soft_paths.items()}
    hard_results: dict[str, list[dict[str, Any]]] = {}
    soft_results: dict[str, list[dict[str, Any]]] = {}

    if config.RUN_HARD_FILTERING:
        for mode in modes:
            print(f"[HardFiltering][{mode}]")
            try:
                rows = run_hard_filtering(
                    queries,
                    frozen_pool,
                    provenance_mode=mode,
                    candidate_provenance_path=config.CANDIDATE_PROVENANCE_PATH,
                    output_path=hard_paths[mode],
                )
            except GoldProvenanceUnavailableError as exc:
                print(exc)
                print()
                continue
            hard_results[mode] = rows
            print(f"queries={len(rows)}")
            print(f"input_candidates={sum(row['input_candidate_count'] for row in rows)}")
            print(f"kept_candidates={sum(row['kept_candidate_count'] for row in rows)}")
            print(f"saved={_display_path(hard_paths[mode])}")
            print()

    if config.RUN_SOFT_RERANKING:
        for mode in modes:
            print(f"[SoftReranking][{mode}]")
            try:
                rows = run_soft_reranking(
                    queries,
                    frozen_pool,
                    provenance_mode=mode,
                    candidate_provenance_path=config.CANDIDATE_PROVENANCE_PATH,
                    soft_lambda=config.SOFT_LAMBDA,
                    field_weights=config.PROVENANCE_FIELD_WEIGHTS,
                    output_path=soft_paths[mode],
                )
            except GoldProvenanceUnavailableError as exc:
                print(exc)
                print()
                continue
            soft_results[mode] = rows
            print(f"lambda={config.SOFT_LAMBDA}")
            print(f"queries={len(rows)}")
            print(f"candidates={sum(row['candidate_count'] for row in rows)}")
            print(f"saved={_display_path(soft_paths[mode])}")
            print()

    for mode in hard_results.keys() & soft_results.keys():
        hard_matches = _field_match_map(hard_results[mode])
        soft_matches = _field_match_map(soft_results[mode])
        if hard_matches != soft_matches:
            raise RuntimeError(
                f"Same-information validation failed for provenance_mode={mode}"
            )
        print(f"Same-information check passed: provenance_mode={mode}")
        print()

    if config.RUN_EVALUATION:
        assessments = read_jsonl(config.CANDIDATE_ANNOTATIONS_PATH)
        expected = sum(len(row["candidates"]) for row in frozen_pool)
        if len(assessments) != expected or any(row["annotation_status"] != "ANNOTATED" for row in assessments):
            print("Official evaluation requires complete relevance annotations for the frozen pool.")
            return "PARTIAL_RELEVANCE_ANNOTATION"
        gold_file = config.GOLD_EVIDENCE_FILE if output is None else output / "gold_evidence.jsonl"
        evaluation = config.EVALUATION_OUTPUT_DIR if output is None else output / "evaluation"
        build_gold_evidence(
            config.QUERY_FILE,
            config.OUTPUT_FILE,
            config.CANDIDATE_ANNOTATIONS_PATH,
            gold_file,
        )
        metrics = evaluate_rankings(
            frozen_pool_path=config.OUTPUT_FILE,
            gold_evidence_path=gold_file,
            output_dir=evaluation,
            hard_output_paths={
                f"hard_{mode}": hard_paths[mode] for mode in hard_results
            },
            soft_output_paths={
                f"soft_{mode}": soft_paths[mode] for mode in soft_results
            },
        )
        counts = metrics["query_counts"]
        print("[Evaluation]")
        print(f"total_queries={counts['total_queries']}")
        print(
            "candidate_answerable_queries="
            f"{counts['candidate_answerable_queries']}"
        )
        print(f"candidate_miss_queries={counts['candidate_miss_queries']}")
        print(f"saved={_display_path(evaluation)}")
        print()
        return "OFFICIAL_EVALUATION_COMPLETE"
    return "RANKINGS_ONLY"


def run_frozen(output: Path) -> None:
    queries = _load_queries(config.QUERY_FILE)
    pool = _load_pinned_frozen_pool(queries)
    output.mkdir(parents=True, exist_ok=False)
    status = _run_provenance_stages(queries, pool, output)
    manifest = {
        "experiment": "rq1", "status": status,
        "queries_sha256": _sha256(config.QUERY_FILE), "pool_sha256": _sha256(config.OUTPUT_FILE),
        "pool_lock_sha256": _sha256(config.CANDIDATE_LOCK_FILE),
        "annotations_sha256": _sha256(config.CANDIDATE_ANNOTATIONS_PATH),
        "ranking_sha256": {path.name: _sha256(path) for path in output.glob("*.jsonl")
                           if path.name.startswith(("hard_filtering_", "soft_reranking_"))},
    }
    (output / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(f"RQ1 results: {output}")


def replay(run_dir: Path, output: Path, *, current_gold: bool = False) -> None:
    manifest_path = run_dir / "manifest.json"
    saved = json.loads(manifest_path.read_text(encoding="utf-8-sig"))
    queries = _load_queries(config.QUERY_FILE)
    pool = _load_pinned_frozen_pool(queries)
    for key, source in (("queries_sha256", config.QUERY_FILE), ("pool_sha256", config.OUTPUT_FILE),
                        ("pool_lock_sha256", config.CANDIDATE_LOCK_FILE)):
        if saved[key] != _sha256(source):
            raise ValueError(f"Saved RQ1 input changed: {source}")
    label_hash = _sha256(config.CANDIDATE_ANNOTATIONS_PATH)
    if label_hash != saved["annotations_sha256"] and not current_gold:
        raise ValueError("RQ1 relevance labels changed. Use --current-gold to explicitly rescore.")
    rankings = {"hard": {}, "soft": {}}
    for name, digest in saved["ranking_sha256"].items():
        if Path(name).name != name or _sha256(run_dir / name) != digest:
            raise ValueError(f"Saved RQ1 ranking checksum mismatch: {name}")
        method = name.split("_", 1)[0]
        if method in rankings:
            mode = Path(name).stem.rsplit("_", 1)[-1]
            rankings[method][f"{method}_{mode}"] = run_dir / name
    if not any(rankings.values()):
        raise ValueError("The saved RQ1 run contains no completed rankings")

    output.mkdir(parents=True, exist_ok=False)
    assessments = read_jsonl(config.CANDIDATE_ANNOTATIONS_PATH)
    total = sum(len(row["candidates"]) for row in pool)
    status = "PARTIAL_RELEVANCE_ANNOTATION"
    if len(assessments) == total and all(row["annotation_status"] == "ANNOTATED" for row in assessments):
        gold_file = output / "gold_evidence.jsonl"
        build_gold_evidence(config.QUERY_FILE, config.OUTPUT_FILE, config.CANDIDATE_ANNOTATIONS_PATH, gold_file)
        evaluate_rankings(frozen_pool_path=config.OUTPUT_FILE, gold_evidence_path=gold_file, output_dir=output,
                          hard_output_paths=rankings["hard"], soft_output_paths=rankings["soft"])
        status = "OFFICIAL_EVALUATION_COMPLETE"
    manifest = {"experiment": "rq1_replay", "source_run": str(run_dir), "status": status,
                "source_manifest_sha256": _sha256(manifest_path), "annotations_sha256": label_hash}
    (output / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(f"RQ1 evaluation {status}: {output}")


def run() -> None:
    logging.basicConfig(level=logging.WARNING, format="%(levelname)s: %(message)s")
    if config.FINAL_QUERY_SET_PENDING:
        raise RuntimeError(
            "Final corpus is frozen, but the final query set and BM25 lock do not "
            "exist; retrieval and experiments are disabled"
        )
    if config.PREPARE_CANDIDATE_PROVENANCE:
        prepare_candidate_provenance(
            config.OUTPUT_FILE,
            config.UNIQUE_CANDIDATES_PATH,
            config.CANDIDATE_PROVENANCE_PATH,
            project_root=config.PROJECT_ROOT,
            preserve_orphans=False,
        )
        return
    if config.PREPARE_CANDIDATE_PROVENANCE_BATCHES:
        stats = prepare_candidate_provenance_batches(
            config.CANDIDATE_PROVENANCE_PATH,
            config.CANDIDATE_PROVENANCE_BATCH_DIR,
        )
        print(
            "Candidate provenance batches: "
            f"{stats.source_files} files / {stats.groups} groups / "
            f"{stats.unannotated_chunks} chunks"
        )
        print(_display_path(config.CANDIDATE_PROVENANCE_BATCH_DIR))
        return
    if config.BUILD_GOLD_EVIDENCE:
        rows = build_gold_evidence(
            config.QUERY_FILE,
            config.OUTPUT_FILE,
            config.CANDIDATE_ANNOTATIONS_PATH,
            config.GOLD_EVIDENCE_FILE,
        )
        print(f"Gold evidence written for {len(rows)} queries")
        print(_display_path(config.GOLD_EVIDENCE_FILE))
        return

    if config.RUN_FROZEN_PROVENANCE_STAGES_ONLY:
        queries = _load_queries(config.QUERY_FILE)
        frozen_pool = _load_pinned_frozen_pool(queries)
        candidate_count = sum(len(row["candidates"]) for row in frozen_pool)
        print(
            f"Loaded pinned frozen candidate pool: {len(frozen_pool)} queries / "
            f"{candidate_count} candidates"
        )
        print("No chunking or retrieval was executed")
        print()
        _run_provenance_stages(queries, frozen_pool)
        return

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
            candidate_count = sum(len(row["candidates"]) for row in locked_pool)
            print(
                f"Loaded locked candidate pool: {len(locked_pool)} queries / "
                f"{candidate_count} candidates"
            )
            print("No retrieval was executed")
            print()
            _run_provenance_stages(queries, locked_pool)
            print("Candidate pool:")
            print(config.OUTPUT_FILE.relative_to(config.PROJECT_ROOT))
            return
        if config.RUN_HARD_FILTERING or config.RUN_SOFT_RERANKING:
            raise RuntimeError(
                "Provenance stages require an existing valid candidate lock; "
                "refusing to execute retrieval"
            )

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
