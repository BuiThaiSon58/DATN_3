"""Run RQ2 raw representation sufficiency metrics (development audit only)."""

from __future__ import annotations

import csv
import hashlib
import importlib.util
import json
import platform
import statistics
import subprocess
from collections import Counter
from datetime import datetime
from pathlib import Path
from typing import Any


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
PATHS = {
    "rq2_manifest": ROOT / "data/gold/rq2/manifest.json",
    "requirements": ROOT / "data/gold/rq2/query_requirements.jsonl",
    "exclusions": ROOT / "data/gold/rq2/rq2_exclusions.jsonl",
    "unit_support": ROOT / "data/gold/rq2/support_annotation/unit_support_draft.jsonl",
    "pair_support": ROOT / "data/gold/rq2/support_annotation/pair_support_review.jsonl",
    "candidate_pool": ROOT / "data/output/rq1/shared/v2/query_candidates_v2.jsonl",
    "candidate_lock": ROOT / "data/output/rq1/shared/v2/query_candidates_v2.lock.json",
    "hard_extracted": ROOT / "data/output/rq1/rq1b/v2/hard_filtering_extracted.jsonl",
    "soft_extracted": ROOT / "data/output/rq1/rq1b/v2/soft_reranking_extracted.jsonl",
    "hard_sgstr": ROOT / "data/output/rq1/rq1c/milestone5/rankings/hard_sgstr.jsonl",
    "soft_sgstr": ROOT / "data/output/rq1/rq1c/milestone5/rankings/soft_sgstr.jsonl",
    "metric_module": ROOT / "data/output/rq2/metrics_foundation/rq2_sufficiency.py",
}
EXPECTED = {
    "candidate_pool": "0560bb6ff6efc7e7a1c4450e49284a9d93cb1fc9c1f14d1d7fe541ad2351f678",
    "candidate_lock": "68e4731663c4bb80f0c582a9312914ec70ee489f5f114991b734daafd4714d2a",
}
KS = (1, 3, 5, 10, 30)


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def read_json(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError(f"{path} must contain an object")
    return value


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    rows = []
    with path.open("r", encoding="utf-8") as handle:
        for line_number, line in enumerate(handle, 1):
            if not line.strip():
                continue
            value = json.loads(line)
            if not isinstance(value, dict):
                raise ValueError(f"{path}:{line_number} must contain an object")
            rows.append(value)
    return rows


def write_json(path: Path, value: Any) -> None:
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def write_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    with path.open("w", encoding="utf-8", newline="\n") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n")


def load_metric_module():
    spec = importlib.util.spec_from_file_location("rq2_sufficiency", PATHS["metric_module"])
    if spec is None or spec.loader is None:
        raise RuntimeError("Cannot load metric module")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def git_commit() -> str | None:
    try:
        return subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True, stderr=subprocess.DEVNULL
        ).strip()
    except (OSError, subprocess.CalledProcessError):
        return None


def main() -> None:
    missing = [str(path) for path in PATHS.values() if not path.is_file()]
    if missing:
        raise FileNotFoundError("Missing inputs: " + ", ".join(missing))
    hashes_before = {name: sha256(path) for name, path in PATHS.items()}
    for name, expected in EXPECTED.items():
        if hashes_before[name] != expected:
            raise RuntimeError(f"Frozen hash mismatch for {name}")

    metric = load_metric_module()
    manifest = read_json(PATHS["rq2_manifest"])
    eligible = tuple(manifest["eligible_query_ids"])
    excluded = tuple(manifest["excluded_query_ids"])
    if len(eligible) != 81 or len(excluded) != 6 or set(eligible) & set(excluded):
        raise RuntimeError("Unexpected RQ2 population")
    eligible_set = set(eligible)

    requirements = metric.normalize_requirements_rows(read_jsonl(PATHS["requirements"]))
    if set(requirements) != eligible_set or sum(map(len, requirements.values())) != 155:
        raise RuntimeError("Requirements are not exactly 81 queries / 155 units")
    if set(metric.normalize_exclusion_rows(read_jsonl(PATHS["exclusions"]))) != set(excluded):
        raise RuntimeError("Exclusions do not match manifest")

    unit_rows = [r for r in read_jsonl(PATHS["unit_support"]) if r.get("query_id") in eligible_set]
    supports = metric.normalize_support_rows(unit_rows, support_field="human_support_sets")
    expected_keys = {(q, u) for q, units in requirements.items() for u in units}
    if set(supports) != expected_keys:
        raise RuntimeError("Unit support mappings do not exactly match requirements")

    pool_all = {}
    for row in read_jsonl(PATHS["candidate_pool"]):
        candidates = sorted(row["candidates"], key=lambda x: x["rank"])
        if [x["rank"] for x in candidates] != list(range(1, 31)):
            raise RuntimeError(f"{row['query_id']}: pool ranks are not 1..30")
        ids = tuple(x["chunk_id"] for x in candidates)
        if len(ids) != len(set(ids)):
            raise RuntimeError(f"{row['query_id']}: duplicate pool IDs")
        pool_all[row["query_id"]] = ids
    if set(pool_all) != eligible_set | set(excluded):
        raise RuntimeError("Frozen pool population is not 87 queries")
    pools = {q: pool_all[q] for q in eligible}

    hard_all = metric.normalize_ranking_rows(
        read_jsonl(PATHS["hard_extracted"]), items_field="ranking", rank_field="final_rank"
    )
    soft_all = metric.normalize_ranking_rows(
        read_jsonl(PATHS["soft_extracted"]), items_field="ranking", rank_field="final_rank"
    )
    hard_sgstr_all = metric.normalize_ranking_rows(
        read_jsonl(PATHS["hard_sgstr"]), items_field="ranking", rank_field="final_rank"
    )
    soft_sgstr_all = metric.normalize_ranking_rows(
        read_jsonl(PATHS["soft_sgstr"]), items_field="ranking", rank_field="final_rank"
    )
    if any(set(rows) != set(pool_all) for rows in (
        hard_all, soft_all, hard_sgstr_all, soft_sgstr_all
    )):
        raise RuntimeError("Hard/Soft Extracted/SG-STR ranking population is not 87 queries")
    rankings = {
        "BM25": pools,
        "HARD_EXTRACTED": {q: hard_all[q] for q in eligible},
        "SOFT_EXTRACTED": {q: soft_all[q] for q in eligible},
        "HARD_SGSTR": {q: hard_sgstr_all[q] for q in eligible},
        "SOFT_SGSTR": {q: soft_sgstr_all[q] for q in eligible},
    }

    results = {}
    for method, method_rankings in rankings.items():
        results[method] = metric.aggregate_rq2_metrics(
            method=method, ks=KS, eligible_query_ids=eligible,
            excluded_query_ids=excluded, required_units_by_query=requirements,
            support_sets_by_query_unit=supports, rankings_by_query=method_rankings,
            candidate_pools_by_query=pools, official_evaluation=False,
            official_manifest=manifest, expected_pool_size=30,
        )

    # Pool coverage must not depend on ranking method. First sufficient rank does.
    pool = results["BM25"]["pool_diagnostics"]
    baseline_pool = [{k: v for k, v in row.items() if k != "first_sufficient_rank"}
                     for row in pool["per_query"]]
    for method in (name for name in rankings if name != "BM25"):
        compared = [{k: v for k, v in row.items() if k != "first_sufficient_rank"}
                    for row in results[method]["pool_diagnostics"]["per_query"]]
        if compared != baseline_pool:
            raise RuntimeError(f"Pool diagnostics differ for {method}")

    per_query = [row for method in rankings for row in results[method]["per_query_metrics"]]
    aggregate = [row.copy() for method in rankings for row in results[method]["aggregate_metrics"]]
    bm25 = {(r["k"], r["population"]): r for r in results["BM25"]["aggregate_metrics"]}
    lookup = {(r["method"], r["query_id"], r["k"]): r for r in per_query}
    for row in aggregate:
        base = bm25[(row["k"], row["population"])]
        row["delta_macro_coverage_vs_bm25"] = round(row["macro_coverage_at_k"] - base["macro_coverage_at_k"], 12)
        row["delta_sufficiency_rate_vs_bm25"] = round(row["sufficiency_rate_at_k"] - base["sufficiency_rate_at_k"], 12)
        if row["population"] == "ALL_ELIGIBLE":
            method, k = row["method"], row["k"]
            row["newly_sufficient_vs_bm25"] = sum(
                lookup[("BM25", q, k)]["sufficiency_at_k"] == 0 and lookup[(method, q, k)]["sufficiency_at_k"] == 1
                for q in eligible)
            row["lost_sufficient_vs_bm25"] = sum(
                lookup[("BM25", q, k)]["sufficiency_at_k"] == 1 and lookup[(method, q, k)]["sufficiency_at_k"] == 0
                for q in eligible)
        else:
            row["newly_sufficient_vs_bm25"] = row["lost_sufficient_vs_bm25"] = None

    pair_rows = [r for r in read_jsonl(PATHS["pair_support"]) if r.get("query_id") in eligible_set]
    pair_index = {(r["query_id"], r["unit_id"], r["chunk_id"]): r for r in pair_rows}
    partial_singletons = []
    for (query_id, unit_id), groups in supports.items():
        for group in groups:
            pair = pair_index.get((query_id, unit_id, group[0])) if len(group) == 1 else None
            if pair and pair.get("proposed_label") == "PARTIAL":
                partial_singletons.append({"query_id": query_id, "unit_id": unit_id,
                                           "chunk_id": group[0], "support_type": pair.get("support_type")})
    support_summary = {
        "required_units": len(supports),
        "units_with_support": sum(bool(x) for x in supports.values()),
        "units_without_support": sum(not x for x in supports.values()),
        "support_set_count": sum(len(x) for x in supports.values()),
        "support_set_size_distribution": dict(sorted(Counter(
            len(group) for groups in supports.values() for group in groups).items())),
        "approved_partial_singleton_count": len(partial_singletons),
        "approved_partial_singletons": partial_singletons,
        "pair_label_counts_eligible": dict(sorted(Counter(r.get("proposed_label") for r in pair_rows).items())),
    }
    first_sufficient_rank_summary = {}
    for method in rankings:
        ranks = [
            row["first_sufficient_rank"]
            for row in results[method]["pool_diagnostics"]["per_query"]
            if row["first_sufficient_rank"] is not None
        ]
        first_sufficient_rank_summary[method] = {
            "sufficient_query_count": len(ranks),
            "insufficient_query_count": len(eligible) - len(ranks),
            "mean_first_sufficient_rank_among_sufficient": round(statistics.fmean(ranks), 12) if ranks else None,
            "median_first_sufficient_rank_among_sufficient": statistics.median(ranks) if ranks else None,
            "min_first_sufficient_rank": min(ranks) if ranks else None,
            "max_first_sufficient_rank": max(ranks) if ranks else None,
        }

    write_jsonl(HERE / "raw_per_query_metrics.jsonl", per_query)
    write_json(HERE / "raw_aggregate_metrics.json", aggregate)
    with (HERE / "raw_aggregate_metrics.csv").open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(aggregate[0]))
        writer.writeheader(); writer.writerows(aggregate)
    write_json(HERE / "raw_pool_diagnostics.json", pool)

    hashes_after = {name: sha256(path) for name, path in PATHS.items()}
    if hashes_after != hashes_before:
        raise RuntimeError("An input changed during evaluation")
    output_names = ("raw_per_query_metrics.jsonl", "raw_aggregate_metrics.json",
                    "raw_aggregate_metrics.csv", "raw_pool_diagnostics.json")
    flags = {k: manifest.get(k) for k in (
        "query_requirements_final", "exclusions_final", "support_mapping_final",
        "evaluation_ready", "whole_RQ2_gold_final")}
    run_manifest = {
        "run_type": "RQ2_RAW_REPRESENTATION_SUFFICIENCY",
        "status": "DEVELOPMENT_AUDIT_NOT_OFFICIAL",
        "created_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "git_commit": git_commit(), "python": platform.python_version(),
        "methods": list(rankings), "cutoffs": list(KS),
        "support_field": "human_support_sets",
        "support_semantics": "current human-approved complete support sets; may include approved derivations",
        "explicitly_not_loaded": ["PDF", "source_eligibility", "SG-STR value-period recovery outputs"],
        "official_evaluation": False, "official_blocking_flags": flags,
        "eligible_query_count": len(eligible), "excluded_query_count": len(excluded),
        "required_unit_count": sum(map(len, requirements.values())),
        "support_summary": support_summary,
        "first_sufficient_rank_summary": first_sufficient_rank_summary,
        "protected_hash_check": "PASS",
        "input_hashes_before": hashes_before, "input_hashes_after": hashes_after,
        "output_hashes": {name: sha256(HERE / name) for name in output_names},
        "validation_reports": {m: results[m]["validation_report"] for m in rankings},
    }
    write_json(HERE / "raw_metrics_manifest.json", run_manifest)
    write_report(aggregate, pool, run_manifest)


def write_report(aggregate: list[dict[str, Any]], pool: dict[str, Any], manifest: dict[str, Any]) -> None:
    rows = [r for r in aggregate if r["population"] == "ALL_ELIGIBLE"]
    lines = [
        "# RQ2 — Raw Evidence Sufficiency Metrics", "",
        "> **DEVELOPMENT/AUDIT, chưa phải kết quả chính thức.** Manifest hiện có "
        "`support_mapping_final=false`, `evaluation_ready=false`, `whole_RQ2_gold_final=false`.", "",
        "## Phạm vi", "",
        "Run dùng 81 query, 155 evidence units và `human_support_sets`; đọc các ranking BM25, "
        "Hard/Soft Extracted và Hard/Soft SG-STR, nhưng không đọc PDF, source eligibility hoặc "
        "value-period recovery output chi tiết. Hard ranking không được backfill.", "",
        "## Kết quả trên toàn bộ 81 query", "",
        "| Phương pháp | k | Macro Coverage@k | Sufficiency Rate@k | Δ Coverage | Δ Sufficiency | Mới đủ | Bị mất |",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for r in rows:
        lines.append(f"| {r['method']} | {r['k']} | {r['macro_coverage_at_k']:.4f} | "
                     f"{r['sufficiency_rate_at_k']:.4f} | {r['delta_macro_coverage_vs_bm25']:+.4f} | "
                     f"{r['delta_sufficiency_rate_vs_bm25']:+.4f} | {r['newly_sufficient_vs_bm25']} | "
                     f"{r['lost_sufficient_vs_bm25']} |")
    lines += ["", "## First Sufficient Rank", "",
              "Chỉ tổng hợp trên các query đạt sufficient trong ranking tương ứng; query không đủ được báo cáo riêng, không gán rank giả.", "",
              "| Phương pháp | Query đủ | Query chưa đủ | Mean FSR | Median FSR | Min–Max |",
              "|---|---:|---:|---:|---:|---:|"]
    for method, summary in manifest["first_sufficient_rank_summary"].items():
        lines.append(
            f"| {method} | {summary['sufficient_query_count']} | {summary['insufficient_query_count']} | "
            f"{summary['mean_first_sufficient_rank_among_sufficient']:.4f} | "
            f"{summary['median_first_sufficient_rank_among_sufficient']:.1f} | "
            f"{summary['min_first_sufficient_rank']}–{summary['max_first_sufficient_rank']} |"
        )
    lines += ["", "## Frozen Top-30", "",
              f"- Pool-sufficient: {pool['pool_sufficient_query_count']}/{pool['query_count']} ({pool['pool_sufficiency_rate']:.4f}).",
              f"- Pool-insufficient: {pool['pool_insufficient_query_count']}/{pool['query_count']}.", "",
              "## Lưu ý", "",
              "- Đây là raw/representation sufficiency theo support annotation hiện tại.",
              f"- Có {manifest['support_summary']['approved_partial_singleton_count']} singleton PARTIAL đã được phê duyệt như derived support và được giữ theo Gold hiện tại.",
              "- Các cột Δ, mới đủ và bị mất được suy ra trực tiếp từ raw metrics.",
              "- Chỉ công bố chính thức sau khi freeze support mapping và mở evaluation gate.", "",
              "## Biểu đồ", "",
              "Sáu nhóm biểu đồ tái lập nằm trong `charts/`: Coverage@k, Sufficiency@k, "
              "delta so với BM25, chuyển trạng thái sufficient, First Sufficient Rank và pool sufficiency.", "",
              "## Integrity", "",
              f"- Pool SHA-256: `{manifest['input_hashes_after']['candidate_pool']}` — PASS.",
              f"- Lock SHA-256: `{manifest['input_hashes_after']['candidate_lock']}` — PASS.",
              "- Hash input trước/sau giống nhau — PASS."]
    (HERE / "RQ2_RAW_METRICS_REPORT.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
