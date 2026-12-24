"""Score the frozen RQ1 release on the saved Top-100 ablation rankings."""
import argparse
import hashlib
import json
from pathlib import Path
from statistics import mean

from experiments.rq1_rq2.metrics import CUTOFFS, evaluate_rq1, paired_metrics

ROOT = Path(__file__).resolve().parents[2]
COLUMNS = ("known_hit", "known_recall", "known_ndcg", "known_rr")


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def rows(path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8-sig").splitlines()]


def score(run_dir):
    gold = ROOT / "data/gold/rq1/final_top100"
    manifest = read(gold / "manifest.json")
    source = read(run_dir / "manifest.json")
    assert manifest["status"] == "FROZEN" and manifest["evaluation_ready"]
    assert all(manifest["required_audits"].values())
    for name, digest in manifest["files_sha256"].items():
        assert sha(gold / name) == digest, name
    assert sha(ROOT / "data/chunks/chunks.jsonl") == source["chunks_sha256"] == manifest["corpus_sha256"]
    assert sha(ROOT / "data/queries/queries.jsonl") == source["queries_sha256"]
    assert sha(gold.parent / "query_candidates_top100.lock.json") == manifest["pool_lock_sha256"]
    for name, digest in source["ranking_sha256"].items():
        assert sha(run_dir / name) == digest, name
    assert source["ranking_sha256"]["bm25_top100.jsonl"] == manifest["pool_sha256"]
    assert sha(gold.parent / "query_candidates_top100.jsonl") == manifest["pool_sha256"]
    pools = {r["query_id"]: [c["chunk_id"] for c in r["candidates"]]
             for r in rows(run_dir / "bm25_top100.jsonl")}
    assert len(pools) == 87 and all(len(ids) == len(set(ids)) == 100 for ids in pools.values())
    rankings = {"bm25": {q: ids[:source["ranker_depth"]] for q, ids in pools.items()}}
    for method in ("hard_off", "hard_on", "soft_off", "soft_on"):
        rankings[method] = {r["query_id"]: [c["chunk_id"] for c in r["ranking"]]
                            for r in rows(run_dir / f"{method}_top30.jsonl")}
        assert rankings[method].keys() == pools.keys()
        assert all(len(ids) == len(set(ids)) <= source["ranker_depth"] and set(ids) <= set(pools[q])
                   for q, ids in rankings[method].items())
    annotations = rows(gold / "candidate_annotations.jsonl")
    assert len(annotations) == 8700 and all(type(r["relevance"]) is int and r["relevance"] in (0, 1) for r in annotations)
    result, unknown = evaluate_rq1(rankings, pools, annotations)
    assert not unknown
    conditional = set(manifest["population"]["candidate_conditional"])
    assert conditional == {r["query_id"] for r in annotations if r["relevance"] == 1}
    views = {}
    for name, population in (("all_queries", set(pools)), ("candidate_conditional", conditional)):
        selected = {method: [r for r in records if r["query_id"] in population]
                    for method, records in result["per_query"].items()}
        aggregate = {}
        for method, records in selected.items():
            aggregate[method] = {str(k): {column: mean(r[column] for r in records if r["k"] == k)
                                         for column in COLUMNS} for k in CUTOFFS}
        views[name] = {"query_count": len(population), "aggregate": aggregate,
                       "paired": paired_metrics(selected, COLUMNS)}
    result.update(status="OFFICIAL_FROZEN_TOP100", views=views, population=manifest["population"],
                  gold_manifest_sha256=sha(gold / "manifest.json"),
                  ranking_manifest_sha256=sha(run_dir / "manifest.json"),
                  ranking_sha256=source["ranking_sha256"])
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-dir", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()
    result = score(args.run_dir)
    args.output_dir.mkdir(parents=True, exist_ok=False)
    (args.output_dir / "RQ1_METRICS.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf8")
    print(json.dumps({name: {method: v["5"] for method, v in view["aggregate"].items()}
                      for name, view in result["views"].items()}, indent=2))


if __name__ == "__main__":
    main()
