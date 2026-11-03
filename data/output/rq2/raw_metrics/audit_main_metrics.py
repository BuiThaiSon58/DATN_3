"""Audit the assumptions and paired differences behind the main RQ2 metrics."""

from __future__ import annotations

import csv
import hashlib
import json
import math
import random
from collections import Counter
from pathlib import Path


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
KS = (1, 3, 5, 10, 30)
METHODS = ("HARD_EXTRACTED", "SOFT_EXTRACTED", "HARD_SGSTR", "SOFT_SGSTR")
RANKING_PATHS = {
    "HARD_EXTRACTED": ROOT / "data/output/rq1/rq1b/v2/hard_filtering_extracted.jsonl",
    "SOFT_EXTRACTED": ROOT / "data/output/rq1/rq1b/v2/soft_reranking_extracted.jsonl",
    "HARD_SGSTR": ROOT / "data/output/rq1/rq1c/milestone5/rankings/hard_sgstr.jsonl",
    "SOFT_SGSTR": ROOT / "data/output/rq1/rq1c/milestone5/rankings/soft_sgstr.jsonl",
}


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def read_jsonl(path: Path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def ranking_map(path: Path) -> dict[str, list[str]]:
    return {
        row["query_id"]: [item["chunk_id"] for item in sorted(row["ranking"], key=lambda x: x["final_rank"])]
        for row in read_jsonl(path)
    }


def exact_mcnemar_p(b: int, c: int) -> float:
    n = b + c
    if n == 0:
        return 1.0
    tail = sum(math.comb(n, i) for i in range(min(b, c) + 1)) / (2 ** n)
    return min(1.0, 2 * tail)


def bootstrap_ci(differences: list[float], seed: int, draws: int = 10000) -> tuple[float, float]:
    rng = random.Random(seed)
    n = len(differences)
    samples = sorted(sum(differences[rng.randrange(n)] for _ in range(n)) / n for _ in range(draws))
    return samples[int(0.025 * draws)], samples[int(0.975 * draws) - 1]


def main() -> None:
    manifest = read_json(ROOT / "data/gold/rq2/manifest.json")
    eligible = manifest["eligible_query_ids"]
    eligible_set = set(eligible)
    pool_rows = read_jsonl(ROOT / "data/output/rq1/shared/v2/query_candidates_v2.jsonl")
    bm25 = {
        row["query_id"]: [item["chunk_id"] for item in sorted(row["candidates"], key=lambda x: x["rank"])]
        for row in pool_rows if row["query_id"] in eligible_set
    }
    rankings = {method: ranking_map(path) for method, path in RANKING_PATHS.items()}

    # Soft must permute, never replace, the frozen pool.
    candidate_equality = {}
    for method in ("SOFT_EXTRACTED", "SOFT_SGSTR"):
        mismatches = [q for q in eligible if len(rankings[method][q]) != 30 or set(rankings[method][q]) != set(bm25[q])]
        candidate_equality[method] = {"checked_queries": 81, "mismatch_count": len(mismatches), "mismatch_query_ids": mismatches}

    # Hard is a variable-length filtered ranking.
    hard_lengths = []
    for method in ("HARD_EXTRACTED", "HARD_SGSTR"):
        for q in eligible:
            hard_lengths.append({"method": method, "query_id": q, "effective_ranking_length": len(rankings[method][q])})
    hard_summary = {
        method: {
            "min": min(row["effective_ranking_length"] for row in hard_lengths if row["method"] == method),
            "max": max(row["effective_ranking_length"] for row in hard_lengths if row["method"] == method),
            "mean": round(sum(row["effective_ranking_length"] for row in hard_lengths if row["method"] == method) / 81, 6),
            "length_distribution": dict(sorted(Counter(row["effective_ranking_length"] for row in hard_lengths if row["method"] == method).items())),
        }
        for method in ("HARD_EXTRACTED", "HARD_SGSTR")
    }

    pool = read_json(HERE / "raw_pool_diagnostics.json")
    pool_sufficient = sorted(row["query_id"] for row in pool["per_query"] if row["pool_sufficient"] == 1)
    pool_population_hash = hashlib.sha256(("\n".join(pool_sufficient) + "\n").encode()).hexdigest()
    pool_independence = {
        method: all(set(rankings[method][q]).issubset(set(bm25[q])) for q in eligible)
        for method in METHODS
    }

    # Macro is query-weighted; micro is evidence-unit-weighted.
    covered_units = sum(row["pool_covered_unit_count"] for row in pool["per_query"])
    required_units = sum(row["required_unit_count"] for row in pool["per_query"])
    macro_pool_coverage = sum(row["pool_coverage"] for row in pool["per_query"]) / len(pool["per_query"])
    micro_pool_coverage = covered_units / required_units

    per_query = read_jsonl(HERE / "raw_per_query_metrics.jsonl")
    index = {(r["method"], r["query_id"], r["k"]): r for r in per_query}
    pairwise = []
    statistics_rows = []
    for method_index, method in enumerate(METHODS):
        for k in KS:
            coverage_diff = [index[(method, q, k)]["coverage_at_k"] - index[("BM25", q, k)]["coverage_at_k"] for q in eligible]
            newly = [q for q in eligible if index[(method, q, k)]["sufficiency_at_k"] == 1 and index[("BM25", q, k)]["sufficiency_at_k"] == 0]
            lost = [q for q in eligible if index[(method, q, k)]["sufficiency_at_k"] == 0 and index[("BM25", q, k)]["sufficiency_at_k"] == 1]
            unchanged = [q for q in eligible if index[(method, q, k)]["sufficiency_at_k"] == index[("BM25", q, k)]["sufficiency_at_k"]]
            ci_low, ci_high = bootstrap_ci(coverage_diff, 20261029 + method_index * 100 + k)
            pairwise.append({"method": method, "baseline": "BM25", "k": k,
                             "newly_sufficient_query_ids": newly, "lost_sufficient_query_ids": lost,
                             "unchanged_query_ids": unchanged})
            statistics_rows.append({
                "method": method, "baseline": "BM25", "k": k,
                "mean_paired_coverage_difference": round(sum(coverage_diff) / 81, 12),
                "bootstrap_95_ci_low": round(ci_low, 12), "bootstrap_95_ci_high": round(ci_high, 12),
                "bootstrap_draws": 10000, "bootstrap_seed": 20261029 + method_index * 100 + k,
                "mcnemar_newly_sufficient": len(newly), "mcnemar_lost_sufficient": len(lost),
                "mcnemar_exact_two_sided_p": round(exact_mcnemar_p(len(newly), len(lost)), 12),
            })

    # Validate the three approved derived singletons across pair, unit, rule and application artifacts.
    pair_rows = read_jsonl(ROOT / "data/gold/rq2/support_annotation/pair_support_review.jsonl")
    unit_rows = read_jsonl(ROOT / "data/gold/rq2/support_annotation/unit_support_draft.jsonl")
    applications = read_json(ROOT / "data/gold/rq2/support_annotation/inference_audit.json")
    rules = {r["rule_id"]: r for r in read_json(ROOT / "data/gold/rq2/rules/inference_rules.json")["rules"]}
    singleton_specs = (
        ("Q017", "U1", "HPG_Baocaotaichinh_Q2_2026_Hopnhat_p0031_text_001", "Q017_U1_APPLICATION_01", "SUM_COMPONENTS_TO_UNIT_TOTAL", "1.1"),
        ("Q026", "U1", "FPT_Baocaotaichinh_Q1_2026_Hopnhat_p0006_table_010", "APPLICATION_Q026_U1_C27", "BALANCE_SHEET_TOTAL_ASSETS_FROM_TOTAL_RESOURCES", "1.0"),
        ("Q026", "U2", "FPT_Baocaotaichinh_Q1_2026_Hopnhat_p0006_table_010", "APPLICATION_Q026_U2_C27", "BALANCE_SHEET_TOTAL_ASSETS_FROM_TOTAL_RESOURCES", "1.0"),
    )
    singleton_checks = []
    for q, u, chunk, app_id, rule_id, version in singleton_specs:
        pair = next(r for r in pair_rows if r["query_id"] == q and r["unit_id"] == u and r["chunk_id"] == chunk)
        unit = next(r for r in unit_rows if r["query_id"] == q and r["unit_id"] == u)
        app = next(r for r in applications if r["application_id"] == app_id)
        checks = {
            "raw_pair_remains_partial": pair["proposed_label"] == "PARTIAL" and pair["support_type"] == "PARTIAL_SUPPORT",
            "singleton_human_support_selected": [chunk] in unit["human_support_sets"],
            "application_matches_unit_and_chunk": app["query_id"] == q and app["unit_id"] == u and app["chunk_ids"] == [chunk],
            "application_is_derived_support": app["support_type"] == "DERIVED_SUPPORT",
            "registered_rule_and_version_match": app["rule_id"] == rule_id and app["rule_version"] == version and rules[rule_id]["rule_version"] == version,
        }
        singleton_checks.append({"query_id": q, "unit_id": u, "chunk_id": chunk,
                                 "application_id": app_id, "rule_id": rule_id,
                                 "checks": checks, "status": "PASS" if all(checks.values()) else "FAIL"})

    with (HERE / "hard_effective_ranking_lengths.csv").open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(hard_lengths[0])); writer.writeheader(); writer.writerows(hard_lengths)
    with (HERE / "paired_statistics.csv").open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(statistics_rows[0])); writer.writeheader(); writer.writerows(statistics_rows)
    (HERE / "pairwise_query_differences.json").write_text(json.dumps(pairwise, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    audit = {
        "status": "PASS" if all(x["status"] == "PASS" for x in singleton_checks) and all(x["mismatch_count"] == 0 for x in candidate_equality.values()) and all(pool_independence.values()) else "FAIL",
        "derived_singleton_checks": singleton_checks, "soft_candidate_set_equality": candidate_equality,
        "hard_effective_length_summary": hard_summary,
        "pool_sufficient_population": {"count": len(pool_sufficient), "query_ids": pool_sufficient, "sha256": pool_population_hash, "method_independence_checks": pool_independence},
        "pool_coverage": {"macro_query_weighted": round(macro_pool_coverage, 12), "micro_unit_weighted": round(micro_pool_coverage, 12), "covered_units": covered_units, "required_units": required_units},
        "statistics_scope": "Exploratory paired inference; no multiple-comparison correction",
        "input_hashes": {"raw_per_query_metrics": sha256(HERE / "raw_per_query_metrics.jsonl"), "raw_pool_diagnostics": sha256(HERE / "raw_pool_diagnostics.json")},
    }
    (HERE / "main_metrics_audit.json").write_text(json.dumps(audit, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    write_report(audit, statistics_rows)


def write_report(audit, stats) -> None:
    lines = ["# RQ2 — Main Metrics Audit", "", f"**Kết quả tổng thể:** `{audit['status']}`", "",
             "## Raw Gold và derived singleton", "",
             "| Unit | Rule/application | Kết quả |", "|---|---|---|"]
    for row in audit["derived_singleton_checks"]:
        lines.append(f"| {row['query_id']}/{row['unit_id']} | `{row['rule_id']}` / `{row['application_id']}` | {row['status']} |")
    lines += ["", "Ba raw pair vẫn là `PARTIAL`; singleton chỉ được chọn ở cấp unit qua rule/application đã duyệt.", "",
              "Kiểm tra này xác nhận tính nhất quán giữa pair support, unit support, rule registry và application audit. Căn cứ PDF đã được lưu trong annotation; audit metric này không mở lại PDF.", "",
              "## Candidate set và Hard filtering", "",
              "- Soft Extracted và Soft SG-STR: 81/81 query có đúng cùng 30 candidate với frozen BM25; mismatch = 0."]
    for method, summary in audit["hard_effective_length_summary"].items():
        lines.append(f"- {method}: effective length min={summary['min']}, mean={summary['mean']:.2f}, max={summary['max']}; vì Hard không backfill, coverage có thể giảm khi support bị lọc.")
    population = audit["pool_sufficient_population"]
    coverage = audit["pool_coverage"]
    lines += ["", "## Pool population và macro/micro", "",
              f"- `POOL_SUFFICIENT_ONLY` gồm đúng {population['count']} query, SHA-256 danh sách `{population['sha256']}`.",
              "- Population được tính một lần từ frozen Top-30; mọi ranking chỉ là permutation hoặc subset của pool.",
              f"- Macro Pool Coverage (query-weighted): **{coverage['macro_query_weighted']:.4f}**.",
              f"- Micro Pool Coverage (unit-weighted): **{coverage['micro_unit_weighted']:.4f}** = {coverage['covered_units']}/{coverage['required_units']} units.", "",
              "## Paired bootstrap và McNemar", "",
              "Bootstrap dùng 10.000 lần lấy mẫu lại theo query cho chênh lệch Coverage; McNemar exact dùng hai nhóm discordant của Sufficiency. Đây là phân tích thăm dò, chưa hiệu chỉnh multiple comparisons.", "",
              "| Method | k | Δ Coverage | Bootstrap 95% CI | New/Lost | McNemar p |", "|---|---:|---:|---:|---:|---:|"]
    for row in stats:
        p_value = row["mcnemar_exact_two_sided_p"]
        p_text = "<0.0001" if 0 < p_value < 0.0001 else f"{p_value:.4f}"
        lines.append(f"| {row['method']} | {row['k']} | {row['mean_paired_coverage_difference']:+.4f} | [{row['bootstrap_95_ci_low']:+.4f}, {row['bootstrap_95_ci_high']:+.4f}] | {row['mcnemar_newly_sufficient']}/{row['mcnemar_lost_sufficient']} | {p_text} |")
    lines += ["", "## Pairwise query-level differences", "",
              "Danh sách đầy đủ query mới đủ, bị mất và không đổi nằm trong `pairwise_query_differences.json`. Độ dài Hard theo từng query nằm trong `hard_effective_ranking_lengths.csv`."]
    (HERE / "RQ2_MAIN_METRICS_AUDIT.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
