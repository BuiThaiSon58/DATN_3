"""Run an isolated BM25 Top-100 retrieval audit without modifying frozen artifacts."""

from __future__ import annotations

import hashlib
import json
import platform
import sys
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))

from src.retrieval.indexer import BM25Index
from src.retrieval.retriever import retrieve


QUERIES = ROOT / "data/queries/queries.jsonl"
CHUNKS = ROOT / "data/chunks/chunks.jsonl"
RQ2_MANIFEST = ROOT / "data/gold/rq2/manifest.json"
FROZEN_POOL = ROOT / "data/output/rq1/shared/v2/query_candidates_v2.jsonl"
FROZEN_LOCK = ROOT / "data/output/rq1/shared/v2/query_candidates_v2.lock.json"
REQUIREMENTS = ROOT / "data/gold/rq2/query_requirements.jsonl"
UNIT_SUPPORT = ROOT / "data/gold/rq2/support_annotation/unit_support_draft.jsonl"
RAW_POOL_DIAGNOSTICS = ROOT / "data/output/rq2/raw_metrics/raw_pool_diagnostics.json"
TOP100 = HERE / "bm25_top100_audit.jsonl"
WORKLIST = HERE / "pool_insufficient_worklist.jsonl"
MANIFEST = HERE / "audit_manifest.json"

EXPECTED_POOL = "0560bb6ff6efc7e7a1c4450e49284a9d93cb1fc9c1f14d1d7fe541ad2351f678"
EXPECTED_LOCK = "68e4731663c4bb80f0c582a9312914ec70ee489f5f114991b734daafd4714d2a"


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def read_jsonl(path: Path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def write_jsonl(path: Path, rows) -> None:
    with path.open("w", encoding="utf-8", newline="\n") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n")


def main() -> None:
    protected = (QUERIES, CHUNKS, RQ2_MANIFEST, FROZEN_POOL, FROZEN_LOCK,
                 REQUIREMENTS, UNIT_SUPPORT, RAW_POOL_DIAGNOSTICS)
    before = {str(path.relative_to(ROOT)).replace("\\", "/"): sha256(path) for path in protected}
    if before["data/output/rq1/shared/v2/query_candidates_v2.jsonl"] != EXPECTED_POOL:
        raise RuntimeError("Frozen Top-30 pool hash mismatch")
    if before["data/output/rq1/shared/v2/query_candidates_v2.lock.json"] != EXPECTED_LOCK:
        raise RuntimeError("Frozen Top-30 lock hash mismatch")

    queries = read_jsonl(QUERIES)
    chunks = read_jsonl(CHUNKS)
    rq2 = read_json(RQ2_MANIFEST)
    eligible = set(rq2["eligible_query_ids"])
    if len(queries) != 87 or len(chunks) != 2383 or len(eligible) != 81:
        raise RuntimeError("Unexpected benchmark population")

    index = BM25Index(chunks, k1=1.5, b=0.75)
    all_rankings = []
    for query in queries:
        all_rankings.append({
            "query_id": query["query_id"], "query": query["query"],
            "candidates": retrieve(index, query["query"], 100),
        })

    frozen = {row["query_id"]: row for row in read_jsonl(FROZEN_POOL)}
    prefix_mismatches = []
    for row in all_rankings:
        expected = frozen[row["query_id"]]["candidates"]
        actual = row["candidates"][:30]
        expected_ids = [item["chunk_id"] for item in expected]
        actual_ids = [item["chunk_id"] for item in actual]
        score_mismatches = [
            rank for rank, (left, right) in enumerate(zip(expected, actual), 1)
            if left["base_score"] != right["base_score"]
        ]
        if expected_ids != actual_ids or score_mismatches:
            prefix_mismatches.append({"query_id": row["query_id"],
                                      "id_match": expected_ids == actual_ids,
                                      "score_mismatch_ranks": score_mismatches})
    if prefix_mismatches:
        raise RuntimeError(f"Audit Top-100 does not reproduce frozen Top-30: {prefix_mismatches}")

    eligible_rows = [row for row in all_rankings if row["query_id"] in eligible]
    write_jsonl(TOP100, eligible_rows)

    diagnostics = read_json(RAW_POOL_DIAGNOSTICS)
    insufficient = {row["query_id"] for row in diagnostics["per_query"] if row["pool_sufficient"] == 0}
    if len(insufficient) != 40:
        raise RuntimeError("Expected exactly 40 pool-insufficient queries")
    requirements = {row["query_id"]: row for row in read_jsonl(REQUIREMENTS)}
    support = {(row["query_id"], row["unit_id"]): row for row in read_jsonl(UNIT_SUPPORT)}
    worklist = []
    for row in eligible_rows:
        query_id = row["query_id"]
        if query_id not in insufficient:
            continue
        units = []
        for unit in requirements[query_id]["required_evidence_units"]:
            annotation = support[(query_id, unit["unit_id"])]
            units.append({
                "unit_id": unit["unit_id"], "unit_type": unit["unit_type"],
                "description": unit["description"],
                "existing_human_support_sets": annotation["human_support_sets"],
            })
        worklist.append({
            "query_id": query_id, "query": row["query"], "required_units": units,
            "rank_31_50": row["candidates"][30:50],
            "rank_51_100": row["candidates"][50:100],
            "audit_status": "UNREVIEWED",
        })
    write_jsonl(WORKLIST, worklist)

    after = {str(path.relative_to(ROOT)).replace("\\", "/"): sha256(path) for path in protected}
    if before != after:
        raise RuntimeError("Protected input changed during audit retrieval")
    payload = {
        "status": "RETRIEVAL_COMPLETE_REVIEW_PENDING",
        "created_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "audit_only": True, "official_metric_inputs_changed": False,
        "query_count_retrieved": 81, "candidate_depth": 100,
        "pool_insufficient_query_count": 40,
        "top30_prefix_match_query_count_all_queries": 87,
        "top30_prefix_mismatches": [],
        "bm25": {"implementation": "src.retrieval.indexer.BM25Index", "k1": 1.5, "b": 0.75,
                 "tokenizer": "fold_vietnamese + casefold + regex [a-z0-9]+",
                 "searchable_fields": ["text", "context.row_label", "context.table_title", "context.section"]},
        "python": platform.python_version(), "python_hash_seed_required": "0",
        "protected_hashes_before": before, "protected_hashes_after": after,
        "outputs": {"bm25_top100_audit.jsonl": sha256(TOP100),
                    "pool_insufficient_worklist.jsonl": sha256(WORKLIST)},
    }
    MANIFEST.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
