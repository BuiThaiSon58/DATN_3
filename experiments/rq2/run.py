"""Evaluate a saved SG-STR on/off run without rebuilding rankings."""

import json
from pathlib import Path

import config
from experiments.rq1_rq2.metrics import evaluate_rq1, evaluate_rq2, value_mappings
from src.settings import profile
from src.sgstr.integration import sha256, write_json
from src.utils.io import read_jsonl, write_jsonl


def run(run_dir: Path, output: Path, *, include_rq1: bool = False, current_gold: bool = False, official: bool = False) -> None:
    manifest_file = run_dir / "manifest.json"
    manifest = json.loads(manifest_file.read_text(encoding="utf-8-sig"))
    if "NOT_SCORED" in manifest.get("evaluation_status", ""):
        raise ValueError("The saved run does not match the annotated corpus or candidate pool")
    updated_references = []
    for file, digest in manifest.get("evaluation_reference_sha256", {}).items():
        path = Path(file.replace("\\", "/"))
        actual = sha256(config.PROJECT_ROOT / path)
        if actual != digest:
            label_reference = (path.is_relative_to(Path("data/gold")) and
                               path != config.CANDIDATE_LOCK_FILE.relative_to(config.PROJECT_ROOT))
            if not (current_gold and label_reference):
                raise ValueError(f"The saved scoring reference changed: {file}. Use --current-gold for an explicit rescore of updated labels.")
            updated_references.append({"path": file, "saved_sha256": digest, "evaluated_sha256": actual})
    ranking_hashes = manifest["ranking_sha256"]

    def verified(name):
        path = run_dir / name
        if sha256(path) != ranking_hashes[name]:
            raise ValueError(f"Ranking checksum mismatch: {path}")
        return read_jsonl(path)

    pool = {row["query_id"]: [item["chunk_id"] for item in row["candidates"]]
            for row in verified("bm25_top100.jsonl")}
    cutoff = profile("retrieval")["ranking_depth"]
    rankings = {"bm25": {q: ids[:cutoff] for q, ids in pool.items()}}
    for name in ("hard_off", "soft_off", "hard_on", "soft_on"):
        rankings[name] = {row["query_id"]: [item["chunk_id"] for item in row["ranking"]]
                          for row in verified(f"{name}_top30.jsonl")}
        if rankings[name].keys() != pool.keys() or any(set(ids) - set(pool[q]) for q, ids in rankings[name].items()):
            raise ValueError(f"Saved ranking is outside the shared pool: {name}")
    original = Path(manifest.get("chunks", run_dir / "chunking/chunks_clean.jsonl"))
    corrected = run_dir / "chunks_sgstr_on.jsonl"
    if not original.is_file():
        original = config.CHUNK_FILE
    if sha256(original) != manifest["chunks_sha256"]:
        raise ValueError("Saved run has a different input corpus")
    if manifest.get("corrected_chunks_sha256") and sha256(corrected) != manifest["corrected_chunks_sha256"]:
        raise ValueError("Saved SG-STR output chunks changed")
    rq2 = evaluate_rq2(config.PROJECT_ROOT, rankings, pool,
                       value_mappings(read_jsonl(original)), value_mappings(read_jsonl(corrected)), official=official)
    if include_rq1 and official:
        from experiments.rq1.evaluate_frozen import score
        rq1 = score(run_dir)
    output.mkdir(parents=True, exist_ok=False)
    write_json(output / "RQ2_METRICS.json", rq2)
    if include_rq1:
        if official:
            unjudged = []
        else:
            rq1, unjudged = evaluate_rq1(rankings, pool, read_jsonl(config.CANDIDATE_ANNOTATIONS_PATH))
        write_json(output / "RQ1_METRICS.json", rq1)
        write_jsonl(output / "TOP100_UNJUDGED_WORKLIST.jsonl", unjudged)
    write_json(output / "manifest.json", {"experiment": "rq2", "source_run": str(run_dir),
                                        "source_manifest_sha256": sha256(manifest_file), "status": rq2["status"],
                                        "saved_evaluation_reference_verified": "evaluation_reference_sha256" in manifest and not updated_references,
                                        "updated_annotation_references": updated_references})
    print(f"Saved ranking evaluation: {output}")
