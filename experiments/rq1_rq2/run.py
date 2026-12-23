"""Run a paired SG-STR ablation through BM25 Top-100, RQ1 and RQ2."""

from __future__ import annotations

import argparse
import json
from collections import Counter
from datetime import datetime
from pathlib import Path
from uuid import uuid4

import config
from src.chunking.pipeline import run_pipeline
from experiments.rq1_rq2.metrics import PAIRS, evaluate_rq1, evaluate_rq2, value_mappings
from src.retrieval.hard_filter import run_hard_filtering
from experiments.rq1.run import _load_pinned_frozen_pool, _load_queries
from src.retrieval.indexer import BM25Index, searchable_text
from src.retrieval.retriever import retrieve
from src.schemas.models import PipelineConfig
from src.settings import profile, repo_path
from src.sgstr.integration import apply_sgstr, evidence_period, load_inference, run_sgstr, sha256, write_json
from src.retrieval.soft_reranker import run_soft_reranking
from src.utils.io import read_jsonl, write_jsonl


BM25_DEPTH = config.TOP_N
OUTPUT_DEPTH = profile("retrieval")["ranking_depth"]
RESULT_ROOT = repo_path(profile("paths")["research_results"]) / "rq1_rq2"


def _evidence_view(provenance):
    return {**provenance, "evidence_periods": [p for period in provenance.get("evidence_periods") or []
                                               if (p := evidence_period(period)) is not None]}


def rank_pair(chunks, corrected, queries, *, bm25_depth=BM25_DEPTH):
    """Reuse one text-only ranking, swapping only evidence periods for provenance scoring."""
    left, right = {r["chunk_id"]: r for r in chunks}, {r["chunk_id"]: r for r in corrected}
    if len(left) != len(chunks) or len(right) != len(corrected) or left.keys() != right.keys():
        raise ValueError("SG-STR off/on chunk populations differ")
    if any(searchable_text(left[k]) != searchable_text(right[k]) for k in left):
        raise ValueError("A temporal-only ablation requires identical BM25 text")
    index = BM25Index(chunks)
    query_views = [{"query_id": q["query_id"], "query": q["query"], "required_fields": q["required_fields"],
                    "gold_query_provenance": _evidence_view(q["gold_query_provenance"])} for q in queries]
    pool = [{"query_id": q["query_id"], "query": q["query"],
             "candidates": retrieve(index, q["query"], bm25_depth)} for q in query_views]
    rankings = {"bm25": {row["query_id"]: [c["chunk_id"] for c in row["candidates"][:OUTPUT_DEPTH]] for row in pool}}
    ranker_rows = {}
    for arm, corpus in (("off", left), ("on", right)):
        view = []
        for row in pool:
            candidates = [{**c, "context": _evidence_view(corpus[c["chunk_id"]]["context"])} for c in row["candidates"]]
            view.append({**row, "candidates": candidates})
        common = dict(provenance_mode="extracted", candidate_provenance_path=config.CANDIDATE_PROVENANCE_PATH)
        rows_by_ranker = {"hard": run_hard_filtering(query_views, view, **common),
                          "soft": run_soft_reranking(query_views, view, soft_lambda=config.SOFT_LAMBDA,
                                                     field_weights=config.PROVENANCE_FIELD_WEIGHTS, **common)}
        for name, rows in rows_by_ranker.items():
            key = f"{name}_{arm}"
            ranker_rows[key] = [{**r, "sgstr_mode": arm, "ranking": r["ranking"][:OUTPUT_DEPTH]} for r in rows]
            rankings[key] = {r["query_id"]: [c["chunk_id"] for c in r["ranking"]] for r in ranker_rows[key]}
    return pool, rankings, ranker_rows


def run(output: Path, *, sgstr_predictions: Path | None = None, rebuild_chunks: bool = False, jobs: int = 4) -> None:
    output.mkdir(parents=True, exist_ok=False)
    chunking = output / "chunking"
    if rebuild_chunks:
        pipeline_config = PipelineConfig(ocr_dpi=config.OCR_DPI, ocr_languages=config.OCR_LANGUAGES,
                                         tesseract_cmd=config.TESSERACT_CMD, tessdata_dir=str(config.TESSDATA_DIR))
        run_pipeline(config.PDF_DIR, chunking, pipeline_config, config.METADATA_FILE)
        chunk_file = chunking / "chunks_clean.jsonl"
    else:
        chunking = config.CHUNK_FILE.parent
        chunk_file = config.CHUNK_FILE
    digest = sha256(chunk_file)
    chunks = read_jsonl(chunk_file)
    inference = sgstr_predictions or output / "sgstr_inference"
    if sgstr_predictions is None:
        run_sgstr(chunking, config.PDF_DIR, inference, jobs=jobs, chunk_file=chunk_file)
    inference_inputs_path = inference / "input_manifest.json"
    if inference_inputs_path.is_file():
        inference_inputs = json.loads(inference_inputs_path.read_text(encoding="utf-8"))
        if inference_inputs["chunks_sha256"] != digest or any(
            sha256(config.PDF_DIR / name) != expected for name, expected in inference_inputs["pdf_sha256"].items()
        ):
            raise ValueError("SG-STR input manifest no longer matches the corpus or source PDFs")
    decisions, evidence = load_inference(inference, digest)
    corrected, adapter = apply_sgstr(chunks, decisions, evidence)
    write_jsonl(output / "chunks_sgstr_on.jsonl", corrected)
    write_jsonl(output / "sgstr_overlay_audit.jsonl", adapter)
    source_counts = Counter("APPLIED_RECONCILE" if r["applied"] else r.get("adapter_rejection", r["decision"]) for r in adapter)

    queries = _load_queries(config.QUERY_FILE)
    pool, rankings, ranker_rows = rank_pair(chunks, corrected, queries)
    write_jsonl(output / "bm25_top100.jsonl", pool)
    for method, rows in ranker_rows.items():
        write_jsonl(output / f"{method}_top30.jsonl", rows)

    manifest = {"experiment": "rq1_rq2", "chunks": str(chunk_file),
                "chunk_rows": len(chunks), "table_rows": len(adapter), "query_count": len(queries),
                "chunks_sha256": digest, "queries_sha256": sha256(config.QUERY_FILE),
                "corrected_chunks_sha256": sha256(output / "chunks_sgstr_on.jsonl"),
                "sgstr_inference": str(inference.resolve()), "sgstr_result_counts": dict(source_counts),
                "bm25_depth": BM25_DEPTH, "ranker_depth": OUTPUT_DEPTH, "hard_backfill": False,
                "query_provenance": "FIXED_ANNOTATED_QUERY_SEMANTICS_IN_BOTH_ARMS",
                "ranker_candidate_provenance": "EXTRACTED_OFF_OR_EFFECTIVE_SGSTR_ON",
                "normalized_evidence_periods": "COMPLETE_INTERVALS_AS_RANGE_IN_BOTH_ARMS",
                "soft_lambda": config.SOFT_LAMBDA, "soft_field_weights": config.PROVENANCE_FIELD_WEIGHTS,
                "ranking_sha256": {p.name: sha256(p) for p in [output / "bm25_top100.jsonl", *output.glob("*_top30.jsonl")]}}
    manifest["ranking_changes"] = {
        on.removesuffix("_on"): {
            "queries_with_changed_ranking": sum(rankings[off][q] != rankings[on][q] for q in rankings[off]),
            "queries_with_changed_membership": sum(set(rankings[off][q]) != set(rankings[on][q]) for q in rankings[off]),
        }
        for off, on in PAIRS
    }
    # Relevance and support Gold are opened only after both rankings are materialized.
    gold_pool = _load_pinned_frozen_pool(queries)
    lock = json.loads(config.CANDIDATE_LOCK_FILE.read_text(encoding="utf-8-sig"))
    pool_ids = {r["query_id"]: [c["chunk_id"] for c in r["candidates"]] for r in pool}
    pool_matches = sum(pool_ids[r["query_id"]] == [c["chunk_id"] for c in r["candidates"]] for r in gold_pool)
    manifest["gold_top100_pool_matches"] = pool_matches
    if digest != lock["corpus_sha256"] or pool_matches != len(queries):
        manifest["evaluation_status"] = "NOT_SCORED_ANNOTATED_CORPUS_OR_POOL_CHANGED"
        write_json(output / "manifest.json", manifest)
        print(f"Rankings written. Existing Gold is bound to a different corpus or pool: {output}")
        return

    rq1, worklist = evaluate_rq1(rankings, pool_ids, read_jsonl(config.CANDIDATE_ANNOTATIONS_PATH))
    rq2 = evaluate_rq2(config.PROJECT_ROOT, rankings, pool_ids, value_mappings(chunks), value_mappings(corrected))
    write_json(output / "RQ1_METRICS.json", rq1)
    write_json(output / "RQ2_METRICS.json", rq2)
    write_jsonl(output / "TOP100_UNJUDGED_WORKLIST.jsonl", worklist)
    rq1_status = "TOP100_RQ1_PARTIAL" if worklist else "TOP100_RQ1_COMPLETE"
    manifest.update(evaluation_status=f"{rq1_status}_AND_DIAGNOSTIC_RQ2_SUPPORT",
                    unjudged_top100_pairs=len(worklist), unjudged_pairs_returned_by_rq1_arms=sum(
                        any(name != "bm25" for name in item["selected_by"]) for item in worklist
                    ))
    gold_dir = config.PROJECT_ROOT / profile("paths")["rq2_gold"]
    rq2_files = profile("experiments/rq2")
    manifest["evaluation_reference_sha256"] = {
        str(p.relative_to(config.PROJECT_ROOT)): sha256(p)
        for p in (config.CANDIDATE_ANNOTATIONS_PATH, config.CANDIDATE_LOCK_FILE,
                  *(gold_dir / rq2_files[k] for k in ("manifest", "requirements", "support", "source_eligibility")),
                  gold_dir / "temporal_approvals.jsonl")
    }
    write_json(output / "manifest.json", manifest)
    print(f"Paired RQ1/RQ2 metrics written: {output}")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, help="New directory for the paired result and diagnostics.")
    parser.add_argument("--sgstr-predictions", type=Path, help="Reuse completed, hash-verified full-corpus inference.")
    settings = profile("experiments/rq1_rq2")
    parser.add_argument("--rebuild-chunks", action="store_true", default=settings["rebuild_chunks"],
                        help="Run chunking into the experiment directory first.")
    parser.add_argument("--jobs", type=int, default=settings["jobs"],
                        help="Number of documents to process in parallel during SG-STR.")
    args = parser.parse_args(argv)
    output = args.output_dir or RESULT_ROOT / f"rq1_rq2_sgstr_{datetime.now():%Y%m%d_%H%M%S}_{uuid4().hex[:8]}"
    run(output.resolve(), sgstr_predictions=args.sgstr_predictions, rebuild_chunks=args.rebuild_chunks, jobs=args.jobs)


if __name__ == "__main__":
    main()
