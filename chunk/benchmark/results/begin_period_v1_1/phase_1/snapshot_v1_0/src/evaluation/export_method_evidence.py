"""Join saved Hard/Soft rankings to frozen evidence, without executing ranking."""

from __future__ import annotations

import argparse
import hashlib
import json
import tempfile
from datetime import datetime, timezone
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
RQ1_GOLD_DIR = ROOT / "data/gold/rq1"
RQ1_ROOT = ROOT / "data/output/rq1"
RQ1A_V2 = RQ1_ROOT / "rq1a/v2"
RQ1B_V2 = RQ1_ROOT / "rq1b/v2"
DEFAULT_OUTPUT = RQ1_ROOT
METHOD_FILES = {
    "hard_gold": "hard_filtering_gold.jsonl",
    "soft_gold": "soft_reranking_gold.jsonl",
    "hard_extracted": "hard_filtering_extracted.jsonl",
    "soft_extracted": "soft_reranking_extracted.jsonl",
}


def read_rows(path: Path) -> list[dict]:
    rows = []
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        row = json.loads(line)
        if not isinstance(row, dict):
            raise ValueError(f"{path}:{number}: expected a JSON object")
        rows.append(row)
    return rows


def index(rows: list[dict], fields: tuple[str, ...]) -> dict:
    result = {}
    for row in rows:
        key = tuple(row[field] for field in fields)
        if key in result:
            raise ValueError(f"Duplicate {fields}: {key}")
        result[key] = row
    return result


def hashes(paths: list[Path]) -> dict[str, str]:
    return {path.relative_to(ROOT).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest()
            for path in paths}


def export(output: Path) -> dict:
    output = output.resolve()
    if output.exists():
        raise FileExistsError(f"Refusing to overwrite existing export: {output}")
    paths = {
        "queries": ROOT / "data/queries/queries.jsonl",
        "pool": RQ1_ROOT / "shared/v2/query_candidates_v2.jsonl",
        "annotations": RQ1_GOLD_DIR / "candidate_annotations.jsonl",
        "comparison": RQ1B_V2 / "error_analysis/chunk_provenance_comparison.jsonl",
    }
    ranking_paths = {method: (RQ1A_V2 if method.endswith("gold") else RQ1B_V2) / name
                     for method, name in METHOD_FILES.items()}
    protected = set(paths.values()) | set(ranking_paths.values()) | {
        ROOT / "config.py", RQ1_ROOT / "shared/v2/query_candidates_v2.lock.json",
        RQ1_GOLD_DIR / "gold_evidence.jsonl",
        RQ1_GOLD_DIR / "candidate_provenance.jsonl",
        RQ1B_V2 / "rq1b_run_manifest.json",
    }
    for folder in (RQ1A_V2 / "evaluation", RQ1B_V2 / "evaluation", RQ1B_V2 / "error_analysis"):
        protected.update(path for path in folder.iterdir()
                         if path.suffix in {".json", ".jsonl"})
    protected_paths = sorted(protected)
    before = hashes(protected_paths)
    queries = index(read_rows(paths["queries"]), ("query_id",))
    pool = index(read_rows(paths["pool"]), ("query_id",))
    annotations = index(read_rows(paths["annotations"]), ("query_id", "chunk_id"))
    comparison = index(read_rows(paths["comparison"]), ("chunk_id",))
    if set(queries) != set(pool) or len(queries) != 87:
        raise ValueError("Expected identical canonical query/pool IDs for 87 queries")
    audit_fields = (
        "difference_fields", "has_semantic_mismatch", "mechanism_status",
        "mechanism_items", "verification_source", "pdf_verified",
        "review_status", "historical_generation_cause_confirmed",
    )
    output.parent.mkdir(parents=True, exist_ok=True)
    summary = {}
    with tempfile.TemporaryDirectory(prefix="method_evidence_", dir=output.parent) as tmp:
        staging = Path(tmp) / "artifact"
        staging.mkdir()
        for method, ranking_path in ranking_paths.items():
            saved_rows = read_rows(ranking_path)
            saved_index = index(saved_rows, ("query_id",))
            if set(saved_index) != set(queries):
                raise ValueError(f"{method}: query IDs differ from canonical queries")
            records = []
            for saved in saved_rows:
                qid = saved["query_id"]
                query = queries[(qid,)]
                candidates = index(pool[(qid,)]["candidates"], ("chunk_id",))
                ranking = saved["ranking"]
                if saved["provenance_mode"] != method.split("_", 1)[1]:
                    raise ValueError(f"{method}/{qid}: provenance mode mismatch")
                if saved["required_fields"] != query["required_fields"]:
                    raise ValueError(f"{method}/{qid}: required fields mismatch")
                index(ranking, ("chunk_id",))
                if [r["final_rank"] for r in ranking] != list(range(1, len(ranking) + 1)):
                    raise ValueError(f"{method}/{qid}: noncontiguous saved ranks")
                if method.startswith("soft") and len(ranking) != len(candidates):
                    raise ValueError(f"{method}/{qid}: Soft candidate conservation failed")
                if method.startswith("hard"):
                    filtered = index(saved["filtered_candidates"], ("chunk_id",))
                    kept = set(index(ranking, ("chunk_id",)))
                    if (kept & set(filtered) or kept | set(filtered) != set(candidates)
                            or saved["kept_candidate_count"] != len(ranking)
                            or saved["input_candidate_count"] != len(candidates)):
                        raise ValueError(f"{method}/{qid}: Hard candidate conservation failed")
                evidence = []
                for entry in ranking:
                    cid = entry["chunk_id"]
                    candidate = candidates[(cid,)]
                    if entry["original_rank"] != candidate["rank"]:
                        raise ValueError(f"{method}/{qid}/{cid}: original rank mismatch")
                    if entry["base_score"] != candidate["base_score"]:
                        raise ValueError(f"{method}/{qid}/{cid}: base score mismatch")
                    if method.startswith("hard") and entry.get("kept") is not True:
                        raise ValueError(f"{method}/{qid}/{cid}: filtered entry in evidence")
                    analysis = comparison[(cid,)]
                    evidence.append({
                        "saved_ranking_entry": entry,
                        "frozen_candidate": candidate,
                        "audit_only": {
                            "relevance_annotation": annotations[(qid, cid)],
                            "provenance_comparison": {key: analysis[key] for key in audit_fields},
                        },
                    })
                records.append({
                    "schema_version": "method_evidence_v1",
                    "method": method,
                    "query_id": qid,
                    "query": query["query"],
                    "gold_query_provenance": query["gold_query_provenance"],
                    "saved_method_output": saved,
                    "evidence_count": len(evidence),
                    "evidence": evidence,
                    "rq2_annotation_status": "NOT_ANNOTATED",
                })
            group = "rq1a" if method.endswith("gold") else "rq1b"
            destination = staging / group / "v2/method_evidence" / f"{method}_evidence.jsonl"
            destination.parent.mkdir(parents=True, exist_ok=True)
            destination.write_text("".join(json.dumps(row, ensure_ascii=False, allow_nan=False)
                                            + "\n" for row in records), encoding="utf-8")
            restored = read_rows(destination)
            if restored != records or [r["saved_method_output"] for r in restored] != saved_rows:
                raise ValueError(f"{method}: export round-trip changed saved values")
            summary[method] = {
                "file": destination.relative_to(staging).as_posix(),
                "queries": len(records),
                "evidence_chunks": sum(r["evidence_count"] for r in records),
                "empty_evidence_queries": sum(not r["evidence"] for r in records),
                "saved_ranking_entries_preserved": True,
                "output_sha256": hashlib.sha256(destination.read_bytes()).hexdigest(),
            }
        if hashes(protected_paths) != before:
            raise ValueError("Protected inputs changed during export")
        manifest = {
            "artifact": "method_evidence_v1",
            "created_at": datetime.now(timezone.utc).isoformat(),
            "generator": "src/evaluation/export_method_evidence.py",
            "generator_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            "source_sha256": before,
            "methods": summary,
            "validation": {
                "protected_files_unchanged": True,
                "query_pool_rank_score_joins_validated": True,
                "retrieval_ranking_evaluation_executed": False,
            },
            "interpretation": [
                "Evidence contains all saved ranked chunks, without a new Top-k choice or padding.",
                "All saved method metadata, scores, weights and decisions are copied without recomputation.",
                "audit_only is post-hoc annotation and is not part of evidence payload or ranking input.",
                "Mechanisms do not establish historical generation-time causes.",
                "Relevance is not sufficiency; covered units and RQ2 sufficiency are not annotated.",
            ],
        }
        manifest_dir = staging / "shared/method_evidence"
        manifest_dir.mkdir(parents=True, exist_ok=True)
        (manifest_dir / "manifest.json").write_text(
            json.dumps(manifest, ensure_ascii=False, indent=2, allow_nan=False) + "\n",
            encoding="utf-8",
        )
        staging.rename(output)
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    print(json.dumps(export(args.output_dir), indent=2))
