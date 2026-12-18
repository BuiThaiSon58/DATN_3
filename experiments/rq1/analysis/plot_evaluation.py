"""Read-only evaluation validation and academic figures; no ranking is executed."""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import statistics
import warnings
from collections import Counter
from pathlib import Path
from typing import Any

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

FILES = ("ranking_metrics.json", "per_query_metrics.jsonl", "hard_diagnostics.json", "soft_diagnostics.json")
ERROR_FILES = (
    "summary.json",
    "statistical_tests.json",
    "chunk_provenance_comparison.jsonl",
    "gold_pair_error_audit.jsonl",
    "per_query_transitions.jsonl",
    "representative_cases.jsonl",
    "manifest.json",
)
METHODS = ("bm25", "hard_gold", "soft_gold")
NAMES = {"bm25": "BM25", "hard_gold": "Hard Gold", "soft_gold": "Soft Gold"}
COLORS = {"bm25": "#8A8A8A", "hard_gold": "#1565C0", "soft_gold": "#F57C00"}
METRICS = ("mrr", "ndcg_at_5", "hit_at_1", "hit_at_5", "recall_at_5")
LABELS = ("MRR", "nDCG@5", "Hit@1", "Hit@5", "Recall@5")
GREEN, GRAY, RED = "#2E7D32", "#D9D9D9", "#C62828"
CANONICAL_BOOTSTRAP_CI_KEY = "unadjusted_paired_bootstrap_95_ci_mean_difference"
LEGACY_BOOTSTRAP_CI_KEYS = (
    "unadjusted_bootstrap_95_ci_mean_difference",
    "bootstrap_95_ci_mean_difference",
)


def load_json(path: Path) -> Any:
    """Load UTF-8 JSON, reporting the missing filename directly."""
    if not path.is_file():
        raise FileNotFoundError(path)
    return json.loads(path.read_text(encoding="utf-8"))


def load_jsonl(path: Path) -> list[dict[str, Any]]:
    """Load strict JSONL with line-numbered errors."""
    if not path.is_file():
        raise FileNotFoundError(path)
    rows = []
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        try:
            row = json.loads(line)
        except json.JSONDecodeError as exc:
            raise ValueError(f"{path}:{number}: {exc}") from exc
        if not isinstance(row, dict):
            raise ValueError(f"{path}:{number}: expected object")
        rows.append(row)
    return rows


def load_evaluation_folder(folder: Path) -> dict[str, Any]:
    """Read exactly the four evaluation sources, not other experiment files."""
    values = [load_jsonl(folder / f) if f.endswith("jsonl") else load_json(folder / f) for f in FILES]
    return dict(zip(("metrics", "rows", "hard", "soft"), values))


def load_error_analysis_folder(folder: Path) -> dict[str, Any]:
    """Load the frozen RQ1b error-analysis artifact."""
    values = [load_jsonl(folder / name) if name.endswith(".jsonl") else load_json(folder / name)
              for name in ERROR_FILES]
    return dict(zip(("summary", "tests", "chunks", "gold_pairs", "transitions",
                     "cases", "manifest"), values))


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


def bootstrap_ci(row: dict[str, Any]) -> list[float] | None:
    """Read the canonical CI key, warning when a legacy artifact is supplied."""
    if CANONICAL_BOOTSTRAP_CI_KEY in row:
        return row[CANONICAL_BOOTSTRAP_CI_KEY]
    for legacy_key in LEGACY_BOOTSTRAP_CI_KEYS:
        if legacy_key in row:
            warnings.warn(
                f"Legacy bootstrap CI key {legacy_key!r} encountered; regenerate the RQ1b artifact",
                UserWarning,
                stacklevel=2,
            )
            return row[legacy_key]
    return None


def mechanism_items(row: dict[str, Any]) -> list[dict[str, Any]]:
    """Read canonical mechanism items with explicit legacy root-cause support."""
    if "mechanism_items" in row:
        return row["mechanism_items"]
    if "root_cause_items" in row:  # Legacy RQ1b error-analysis schema.
        warnings.warn(
            "Legacy root_cause_items encountered; regenerate the RQ1b artifact",
            UserWarning,
            stacklevel=2,
        )
        return row["root_cause_items"]
    return []


def mechanism_counts(summary: dict[str, Any]) -> dict[str, int]:
    """Read canonical mechanism counts with explicit legacy support."""
    canonical = "observed_or_reproduced_mechanism_label_counts_overlapping"
    if canonical in summary:
        return summary[canonical]
    if "root_cause_label_counts_overlapping" in summary:  # Legacy RQ1b schema.
        warnings.warn(
            "Legacy root_cause_label_counts_overlapping encountered; regenerate the RQ1b artifact",
            UserWarning,
            stacklevel=2,
        )
        return summary["root_cause_label_counts_overlapping"]
    raise KeyError(canonical)


def close(actual: float, expected: float, label: str) -> None:
    require(math.isfinite(actual) and math.isclose(actual, expected, abs_tol=1e-9, rel_tol=1e-9),
            f"{label}: actual={actual}, expected={expected}")


def validate_evaluation(data: dict[str, Any]) -> dict[str, Any]:
    """Cross-check per-query ranks, aggregates and diagnostics before writing plots."""
    metrics, rows = data["metrics"], data["rows"]
    methods = [k for k, v in metrics.items() if isinstance(v, dict) and "all_queries" in v]
    require(set(METHODS) <= set(methods), f"Required methods missing: {METHODS}")
    counts = metrics["query_counts"]
    total, answerable, misses = (counts[k] for k in ("total_queries", "candidate_answerable_queries", "candidate_miss_queries"))
    require(all(type(x) is int and x >= 0 for x in (total, answerable, misses)), "Invalid query counts")
    require(total > 0 and answerable > 0 and answerable + misses == total, "Invalid/empty evaluation views")
    require(len(rows) == total * len(methods), "Per-query record count mismatch")
    index = {(r["method"], r["query_id"]): r for r in rows}
    require(len(index) == len(rows), "Duplicate method/query record")
    ids = [r["query_id"] for r in rows if r["method"] == "bm25"]
    require(len(ids) == total and len(set(ids)) == total, "Invalid BM25 query IDs")
    subset = {q for q in ids if index["bm25", q]["candidate_answerable"]}
    require(len(subset) == answerable, "Conditional subset count mismatch")
    for method in methods:
        require({q for m, q in index if m == method} == set(ids), f"Query set mismatch: {method}")
        for q in ids:
            r, base = index[method, q], index["bm25", q]
            require(type(r["candidate_answerable"]) is bool, f"Invalid candidate_answerable: {q}")
            require(r["candidate_answerable"] == base["candidate_answerable"], f"Subset changed: {method}/{q}")
            require(len(r["gold_ids"]) == len(set(r["gold_ids"])) == r["gold_count"], f"Gold count/duplicates: {q}")
            require(set(r["gold_ids"]) == set(base["gold_ids"]), f"Gold changed between methods: {q}")
            size = r["ranking_size"]
            require(type(size) is int and size >= 0, f"Invalid ranking size: {q}")
            audit = r["gold_rank_audit"]
            require(len(audit) == r["gold_count"] and {x["chunk_id"] for x in audit} == set(r["gold_ids"]), f"Gold audit mismatch: {q}")
            ranks = [x["rank"] for x in audit if x["rank"] is not None]
            require(all(type(x) is int and 1 <= x <= size for x in ranks), f"Invalid rank: {q}")
            require(len(ranks) == len(set(ranks)) and sorted(ranks) == r["gold_ranks"], f"Rank audit mismatch: {q}")
            best = min(ranks) if ranks else None
            require(best == r["best_gold_rank"], f"Best rank mismatch: {q}")
            if method == "bm25":
                require(bool(ranks) == r["candidate_answerable"], f"Answerability inconsistent: {q}")
            if method == "soft_gold":
                require(size == base["ranking_size"], f"Soft ranking size changed: {q}")
            if method == "hard_gold":
                require(size <= base["ranking_size"], f"Hard ranking grew: {q}")
            g = r["gold_count"]
            idcg = sum(1 / math.log2(i + 1) for i in range(1, min(g, 5) + 1))
            expected = {
                "rr": 1 / best if best else 0.,
                "hit_at_1": float(1 in ranks), "hit_at_5": float(any(x <= 5 for x in ranks)),
                "recall_at_5": sum(x <= 5 for x in ranks) / g if g else 0.,
                "ndcg_at_5": sum(1 / math.log2(x + 1) for x in ranks if x <= 5) / idcg if idcg else 0.,
            }
            for k, value in expected.items():
                require(0 <= r[k] <= 1, f"Metric out of bounds: {method}/{q}/{k}")
                close(r[k], value, f"{method}/{q}/{k}")
        for view, selected in (("all_queries", ids), ("candidate_conditional", [q for q in ids if q in subset])):
            aggregate = metrics[method][view]
            require(aggregate["num_queries"] == len(selected), f"Denominator mismatch: {method}/{view}")
            for k in METRICS:
                require(0 <= aggregate[k] <= 1, f"Aggregate out of bounds: {k}")
                field = "rr" if k == "mrr" else k
                close(aggregate[k], statistics.mean(index[method, q][field] for q in selected), f"Aggregate {method}/{view}/{k}")
    pool_pairs = sum(index["bm25", q]["ranking_size"] for q in ids)
    sizes = {index["bm25", q]["ranking_size"] for q in ids}
    pool_label = f"Top-{next(iter(sizes))}" if len(sizes) == 1 else "variable-size pool"
    gold_pairs = sum(len(index["bm25", q]["gold_ranks"]) for q in ids)
    h, s = data["hard"]["hard_gold"], data["soft"]["soft_gold"]
    retained = sum(index["hard_gold", q]["ranking_size"] for q in ids)
    survived = sum(len(index["hard_gold", q]["gold_ranks"]) for q in ids)
    require(h["filtered_candidate_count"] + retained == pool_pairs, "Hard candidate conservation failed")
    require(h["gold_in_frozen_pool"] == s["gold_in_frozen_pool"] == gold_pairs, "Gold pair count mismatch")
    require(h["gold_survived_hard"] == survived and survived + h["gold_filtered_by_hard"] == gold_pairs, "Hard Gold conservation failed")
    close(h["gold_survival_rate"], survived / gold_pairs if gold_pairs else 0., "Gold survival")
    lost = {(q, a["chunk_id"]) for q in ids for a in index["hard_gold", q]["gold_rank_audit"] if a["rank"] is None
            and any(b["chunk_id"] == a["chunk_id"] and b["rank"] is not None for b in index["bm25", q]["gold_rank_audit"])}
    require(len(h["filtered_gold_audit"]) == len(lost) and {(x["query_id"], x["chunk_id"]) for x in h["filtered_gold_audit"]} == lost, "Filtered Gold audit mismatch")
    require(all(type(v) is int and 0 <= v <= h["filtered_candidate_count"] for v in h["failed_field_counts"].values()), "Invalid overlapping field counts")
    expected_changes = {}
    for q in ids:
        sr = {a["chunk_id"]: a["rank"] for a in index["soft_gold", q]["gold_rank_audit"]}
        for a in index["bm25", q]["gold_rank_audit"]:
            if a["rank"] is not None:
                require(sr[a["chunk_id"]] is not None, f"Soft lost Gold: {q}")
                expected_changes[q, a["chunk_id"]] = (a["rank"], sr[a["chunk_id"]])
    audit = s.get("gold_rank_change_audit")
    if audit is not None:
        require(len(audit) == len(expected_changes) and {(a["query_id"], a["chunk_id"]) for a in audit} == set(expected_changes), "Soft rank audit coverage mismatch")
        for a in audit:
            old, new = expected_changes[a["query_id"], a["chunk_id"]]
            require((a["bm25_rank"], a["soft_rank"], a["rank_change"]) == (old, new, old-new), "Rank-change convention mismatch")
    changes = [old-new for old, new in expected_changes.values()]
    for field, count in (("gold_promoted", sum(x > 0 for x in changes)), ("gold_unchanged", changes.count(0)), ("gold_demoted", sum(x < 0 for x in changes))):
        require(s[field] == count, f"Soft movement mismatch: {field}")
    if changes:
        close(s["mean_gold_rank_change"], statistics.mean(changes), "Mean change")
        close(s["median_gold_rank_change"], statistics.median(changes), "Median change")
    pd = s.get("provenance_score_diagnostic")
    if pd:
        require(pd["relevant_candidate_count"] == gold_pairs and pd["non_relevant_candidate_count"] == pool_pairs-gold_pairs, "Score diagnostic counts mismatch")
        require(0 <= pd["non_relevant_with_provenance_score_1"] <= pd["non_relevant_candidate_count"], "Invalid perfect-negative count")
        for group in ("relevant", "non_relevant"):
            for stat in ("mean", "median"):
                value = pd[f"{stat}_{group}_provenance_score"]
                require(value is None or 0 <= value <= 1, "Invalid provenance score summary")
    print("=== Evaluation validation ===")
    print(f"Total queries: {total}\nCandidate-answerable: {answerable}\nCandidate-miss: {misses}\nTotal per-query records: {len(rows)}")
    print("Methods discovered:", methods, "\nMetrics discovered:", list(METRICS))
    print(f"Gold pairs: {gold_pairs}\nHard Gold survived: {survived}\nHard Gold filtered: {h['gold_filtered_by_hard']}")
    print(f"Soft promoted: {s['gold_promoted']}\nSoft unchanged: {s['gold_unchanged']}\nSoft demoted: {s['gold_demoted']}\nValidation: PASS")
    for label, actual, reference in (("queries", total, 87), ("answerable", answerable, 65), ("misses", misses, 22), ("records", len(rows), 261), ("Gold pairs", gold_pairs, 97)):
        if actual != reference:
            print(f"CROSS-CHECK CONFLICT: prompt {label}~{reference}; actual={actual}. Using actual files.")
    if not metrics.get("metric_degradation"):
        print("Gold-vs-Extracted degradation: NOT AVAILABLE (not zero).")
    return dict(index=index, ids=ids, subset=subset, total=total, answerable=answerable, misses=misses,
                pool_pairs=pool_pairs, pool_label=pool_label, retained=retained, changes=expected_changes)


def canvas(title: str, subtitle: str = "", caption: str = "") -> tuple[Any, Any]:
    fig, ax = plt.subplots(figsize=(10, 5.5))
    fig.subplots_adjust(left=.10, right=.97, bottom=.22, top=.76)
    fig.suptitle(title, y=.97, fontsize=16, fontweight="bold")
    fig.text(.5, .88, subtitle, ha="center", fontsize=10)
    fig.text(.10, .035, caption, fontsize=9, va="bottom")
    ax.spines[["top", "right"]].set_visible(False)
    ax.set_axisbelow(True)
    ax.grid(axis="y", color="#E6E6E6", linewidth=.6)
    return fig, ax


def save(fig: Any, folder: Path, name: str) -> None:
    for ext in ("png", "pdf"):
        fig.savefig(folder / f"{name}.{ext}", dpi=300, facecolor="white", bbox_inches="tight")
    plt.close(fig)
    print("Generated:", name, "(PNG + PDF)")


def grouped(ax: Any, groups: list[str], series: list[tuple[str, list[float], str]], signed: bool = False) -> None:
    width = .8 / len(series)
    for j, (label, values, color) in enumerate(series):
        positions = [i-.4+width/2+j*width for i in range(len(groups))]
        bars = ax.bar(positions, values, width*.92, label=label, color=color)
        ax.bar_label(bars, labels=[f"{x:+.3f}" if signed else f"{x:.3f}" for x in values], padding=3, fontsize=9)
    ax.set_xticks(range(len(groups)), groups)
    ax.legend(loc="upper center", bbox_to_anchor=(.5, 1.19), ncol=len(series), frameon=False)


def plot_main_ranking(d: dict, v: dict, out: Path) -> None:
    fig, ax = canvas("RQ1a Ranking Performance — Candidate-Conditional Queries",
                     f"{v['answerable']} queries with at least one Gold evidence candidate in the frozen BM25 {v['pool_label']}", "Higher is better. Gold provenance condition.")
    grouped(ax, list(LABELS), [(NAMES[m], [d['metrics'][m]['candidate_conditional'][k] for k in METRICS], COLORS[m]) for m in METHODS])
    ax.set_ylim(0, 1.05)
    ax.set_ylabel("Metric score")
    save(fig, out, "01_rq1a_candidate_conditional")


def plot_improvement_over_bm25(d: dict, v: dict, out: Path) -> None:
    fig, ax = canvas("Absolute Improvement over BM25", f"Candidate-conditional evaluation (n={v['answerable']})", "Absolute differences, not relative percentages.")
    grouped(ax, list(LABELS), [(NAMES[m], [d['metrics'][m]['candidate_conditional'][k]-d['metrics']['bm25']['candidate_conditional'][k] for k in METRICS], COLORS[m]) for m in METHODS[1:]], True)
    ax.axhline(0, color="black", linewidth=.8)
    ax.margins(y=.2)
    ax.set_ylabel("Absolute metric gain")
    save(fig, out, "02_improvement_over_bm25")


def stacked(ax: Any, values: list[int], labels: list[str], colors: list[str]) -> None:
    total, left = sum(values), 0
    for value, label, color in zip(values, labels, colors):
        ax.barh(0, value, left=left, color=color, height=.45, label=label)
        if value:
            ax.text(left+value/2, 0, f"{value:,}\n{value/total:.1%}", ha="center", va="center",
                    color="white" if color == COLORS['hard_gold'] else "black", fontsize=12)
        left += value
    ax.set_xlim(0, max(total, 1))
    ax.set_ylim(-.6, .6)
    ax.set_yticks([])
    ax.legend(loc="upper center", bbox_to_anchor=(.5, 1.18), ncol=2, frameon=False)
    ax.grid(False)


def plot_candidate_coverage(d: dict, v: dict, out: Path) -> None:
    fig, ax = canvas(f"Frozen {v['pool_label']} Candidate Coverage", f"{v['total']} queries; coverage is based on annotated relevance in the frozen pool",
                     "Candidate-miss is a pool-level condition and should not be interpreted as corpus-level\nretrieval failure without exhaustive corpus-level Gold.")
    stacked(ax, [v['answerable'], v['misses']], ["Candidate-answerable", "Candidate-miss"], [COLORS['hard_gold'], GRAY])
    ax.set_xlabel("Number of queries")
    save(fig, out, "03_candidate_pool_coverage")


def plot_hard_diagnostics(d: dict, v: dict, out: Path) -> None:
    h = d['hard']['hard_gold']
    fig, ax = canvas("Hard Gold Filtering Diagnostic", "Candidate-pair filtering and preservation of annotated relevant evidence",
                     f"Gold in pool: {h['gold_in_frozen_pool']}   |   Gold survived: {h['gold_survived_hard']}   |   Gold filtered: {h['gold_filtered_by_hard']}\nGold survival rate: {h['gold_survival_rate']:.1%}. Counts refer to query–candidate pairs, not unique chunks.")
    stacked(ax, [h['filtered_candidate_count'], v['retained']], ["Filtered", "Retained"], [GRAY, COLORS['hard_gold']])
    ax.set_xlabel("Number of query–candidate pairs")
    save(fig, out, "04_hard_gold_filtering")
    fields = h['failed_field_counts']
    fig, ax = canvas("Hard Filtering — Provenance Field Mismatches", "One candidate may fail multiple provenance fields",
                     "Field-failure counts are overlapping, not mutually exclusive.")
    bars = ax.barh(list(fields), list(fields.values()), color=COLORS['hard_gold'])
    ax.bar_label(bars, padding=4)
    ax.invert_yaxis()
    ax.margins(x=.16)
    ax.grid(False)
    ax.set_xlabel("Query–candidate pairs failing each field")
    save(fig, out, "04b_hard_field_failures")


def plot_soft_movement(d: dict, v: dict, out: Path) -> None:
    s = d['soft']['soft_gold']
    caption = "Rank change = BM25 rank − Soft rank. Positive values indicate promotion."
    if s['gold_demoted'] == 0:
        caption += "\nNo Gold relevant candidate was demoted in this Gold run; not an Extracted-mode claim."
    fig, ax = canvas("Gold Evidence Movement under Soft Reranking", f"{s['gold_in_frozen_pool']} relevant query–candidate pairs in the frozen pool", caption)
    bars = ax.bar(["Promoted", "Unchanged", "Demoted"], [s[k] for k in ('gold_promoted','gold_unchanged','gold_demoted')], color=[GREEN, '#9E9E9E', RED])
    ax.bar_label(bars, padding=4)
    ax.margins(y=.25)
    ax.set_ylabel("Relevant query–candidate pairs")
    ax.text(.98, .95, f"Mean rank improvement: {s['mean_gold_rank_change']:.3f}\nMedian rank improvement: {s['median_gold_rank_change']:.3f}", transform=ax.transAxes, ha="right", va="top", fontsize=10)
    save(fig, out, "05_soft_gold_rank_movement")


def plot_provenance_relevance(d: dict, v: dict, out: Path) -> None:
    p = d['soft']['soft_gold'].get('provenance_score_diagnostic')
    if not p or any(p.get(f'{stat}_{group}_provenance_score') is None for stat in ('mean','median') for group in ('relevant','non_relevant')):
        print("SKIP figure 06: no complete provenance-score summaries")
        return
    fig, ax = canvas("Provenance Score vs Relevance", f"{p['non_relevant_with_provenance_score_1']} non-relevant pairs still have provenance score = 1.0",
                     "Provenance compatibility ≠ content relevance.\nAggregate statistics only; no raw score distribution is inferred.")
    grouped(ax, [f"Relevant (n={p['relevant_candidate_count']})", f"Non-relevant (n={p['non_relevant_candidate_count']})"], [(stat.title(), [p[f'{stat}_{group}_provenance_score'] for group in ('relevant','non_relevant')], color) for stat,color in [('mean',COLORS['hard_gold']),('median',COLORS['soft_gold'])]])
    ax.set_ylim(0, 1.05)
    ax.set_ylabel("Provenance score")
    save(fig, out, "06_provenance_vs_relevance")


def plot_soft_rank_changes(d: dict, v: dict, out: Path) -> None:
    changes = sorted([(old-new, q, c) for (q,c),(old,new) in v['changes'].items()])
    if not changes:
        print("SKIP figure 07: no Gold ranks available")
        return
    fig, ax = canvas("Per-Evidence Rank Change under Soft Gold", "Positive values indicate promotion relative to BM25", "Each point is one relevant query–candidate pair; ordered by rank change.")
    values = [x[0] for x in changes]
    ax.scatter(range(1,len(values)+1), values, s=23, c=[GREEN if x>0 else RED if x<0 else '#9E9E9E' for x in values])
    ax.axhline(0, color='black', linewidth=.7)
    ax.axhline(statistics.median(values), color=COLORS['soft_gold'], linestyle='--', linewidth=1, label=f"Median = {statistics.median(values):g}")
    ax.legend(frameon=False, loc='upper left')
    ax.set_xlabel("Gold query–candidate pair index (sorted)")
    ax.set_ylabel("BM25 rank − Soft rank")
    ax.margins(y=.2)
    targets = [len(changes)-1] + [i for i,x in enumerate(changes) if x[1]=='Q084']
    for i in dict.fromkeys(targets):
        gain,q,_ = changes[i]
        ax.annotate(f"{q}: {gain:+d}", (i+1,gain), xytext=(-55,18), textcoords='offset points', arrowprops=dict(arrowstyle='-', color='gray'), fontsize=9)
    save(fig, out, "07_soft_rank_change_distribution")


def plot_q084_case(d: dict, v: dict, out: Path) -> None:
    if 'Q084' not in v['ids']:
        print("SKIP figure 08: Q084 absent")
        return
    rows = [v['index'][m,'Q084'] for m in METHODS]
    if any(r['best_gold_rank'] is None for r in rows):
        print("SKIP figure 08: Q084 Gold missing from a ranking")
        return
    ranks = [r['best_gold_rank'] for r in rows]
    gain = ranks[0]-ranks[2]
    fig, ax = canvas("Q084 — Rank of the Correct Evidence", "Best annotated Gold evidence rank; question text is not available in these evaluation files",
                     f"Soft rank improvement relative to BM25: {gain:+d} positions. Lower rank is better.\nRanking sizes: " + "; ".join(f"{NAMES[m]}={r['ranking_size']}" for m,r in zip(METHODS,rows)))
    ax.axvspan(.5,5.5,color=GREEN,alpha=.07)
    ax.axvline(5.5,color=GREEN,linestyle='--',linewidth=.8)
    for y,(m,rank) in enumerate(zip(METHODS,ranks)):
        ax.hlines(y,1,rank,color=COLORS[m],linewidth=2)
        ax.scatter(rank,y,color=COLORS[m],s=90,zorder=3)
        ax.text(rank+.5,y,str(rank),va='center')
    ax.set_yticks(range(3),[NAMES[m] for m in METHODS])
    ax.set_ylim(2.6,-.6)
    ax.set_xlim(.5,max(r['ranking_size'] for r in rows)+1)
    ax.set_xlabel("Rank (1 is best; shaded region is Top-5)")
    save(fig, out, "08_q084_case_study")


def plot_all_vs_conditional(d: dict, v: dict, out: Path) -> None:
    fig, axes = plt.subplots(1,3,figsize=(10,5.5),sharey=True)
    fig.subplots_adjust(top=.77,bottom=.24,left=.13,right=.97,wspace=.15)
    fig.suptitle("All Queries vs Candidate-Conditional Evaluation",fontsize=16,fontweight='bold',y=.97)
    fig.text(.5,.88,f"The {v['answerable']}-query conditional view is a subset of the {v['total']}-query benchmark",ha='center',fontsize=10)
    for ax,k,label in zip(axes,('mrr','ndcg_at_5','hit_at_5'),('MRR','nDCG@5','Hit@5')):
        for y,m in enumerate(METHODS):
            a,b=(d['metrics'][m][view][k] for view in ('all_queries','candidate_conditional'))
            ax.plot([a,b],[y,y],color=COLORS[m],linewidth=2)
            ax.scatter(a,y,facecolors='white',edgecolors=COLORS[m],s=65,zorder=3)
            ax.scatter(b,y,color=COLORS[m],s=65,zorder=3)
            ax.text(a,y+.18,f'{a:.3f}',ha='center',fontsize=8)
            ax.text(b,y-.25,f'{b:.3f}',ha='center',fontsize=8)
        ax.set_title(label)
        ax.set_xlim(0,1.05)
        ax.set_ylim(2.6,-.6)
        ax.set_yticks(range(3),[NAMES[m] for m in METHODS])
        ax.spines[['top','right']].set_visible(False)
        ax.grid(axis='x',alpha=.2)
    caption='Open markers: All Queries. Filled markers: Candidate-Conditional.'
    if d['metrics']['evaluation_policy'].get('empty_gold_query_metrics') == 0.:
        caption+='\nThe lower all-query scores partly reflect candidate-miss queries receiving zero metrics\nunder the evaluation policy.'
    fig.text(.1,.04,caption,fontsize=9)
    save(fig,out,'09_all_vs_candidate_conditional')


def console_analysis(d: dict, v: dict) -> None:
    print('\n=== RQ1 Evaluation Summary ===')
    print(f"Queries: total={v['total']}, candidate-answerable={v['answerable']}, candidate-miss={v['misses']}")
    print('\n=== Candidate-Conditional ===')
    for m in METHODS:
        print(NAMES[m], {k:d['metrics'][m]['candidate_conditional'][k] for k in METRICS})
    print('\n=== Hit@5 Query Counts ===')
    for m in METHODS:
        hits=sum(v['index'][m,q]['hit_at_5']==1 for q in v['subset'])
        close(hits,d['metrics'][m]['candidate_conditional']['hit_at_5']*v['answerable'],f'{m} Hit@5 count')
        print(f'{NAMES[m]}: {hits}/{v["answerable"]}')
    print('\n=== Hard Diagnostics ===')
    print('Total pairs:',v['pool_pairs'],'Retained:',v['retained'])
    print(json.dumps(d['hard']['hard_gold'],indent=2))
    print('\n=== Soft Diagnostics ===')
    print(json.dumps({k:x for k,x in d['soft']['soft_gold'].items() if k!='gold_rank_change_audit'},indent=2))
    index,ids=v['index'],v['ids']
    selected={q for q in ('Q070','Q084') if q in ids}
    if v['changes']:
        key=max(v['changes'],key=lambda key:v['changes'][key][0]-v['changes'][key][1])
        selected.add(key[0])
        print('Largest Soft pair promotion:',key,v['changes'][key])
    hard_best=max(ids,key=lambda q:index['hard_gold',q]['rr']-index['bm25',q]['rr'])
    selected.add(hard_best)
    print('Largest Hard RR gain:',hard_best)
    for label,predicate in (
        ('Soft misses Top-5 despite Gold in pool',lambda q:q in v['subset'] and not index['soft_gold',q]['hit_at_5']),
        ('Multiple Gold',lambda q:index['bm25',q]['gold_count']>1),
        ('BM25 Gold already #1',lambda q:index['bm25',q]['best_gold_rank']==1),
        ('Candidate misses',lambda q:q not in v['subset'])):
        found=[q for q in ids if predicate(q)]
        print(label,found)
        selected.update(found[:2])
    print('\n=== Representative query analysis (no query text inferred) ===')
    print('query_id method gold_count best_gold_rank ranking_size RR Hit@5 Recall@5')
    for q in ids:
        if q in selected:
            for m in METHODS:
                r=index[m,q]
                print(q,m,r['gold_count'],r['best_gold_rank'],r['ranking_size'],r['rr'],r['hit_at_5'],r['recall_at_5'])


def validate_error_analysis(data: dict[str, Any], folder: Path) -> dict[str, Any]:
    """Validate RQ1b error-analysis counts and frozen output hashes."""
    summary, tests = data["summary"], data["tests"]
    chunks, pairs, transitions = data["chunks"], data["gold_pairs"], data["transitions"]
    scope = summary["scope"]
    require(len(chunks) == scope["unique_chunks"], "Unique-chunk count mismatch")
    require(len({row["chunk_id"] for row in chunks}) == len(chunks), "Duplicate chunk_id in error analysis")
    require(len(pairs) == scope["gold_pairs_in_frozen_pool"], "Gold-pair count mismatch")
    require(len({(row["query_id"], row["chunk_id"]) for row in pairs}) == len(pairs),
            "Duplicate query/chunk Gold pair")
    require(len(transitions) == scope["candidate_answerable_queries"], "Transition-query count mismatch")

    mismatch_rows = [row for row in chunks if row["has_semantic_mismatch"]]
    semantic = summary["semantic_mismatch"]
    require(len(mismatch_rows) == semantic["unique_chunks_with_any_mismatch"], "Mismatch count mismatch")
    by_field = Counter(field for row in mismatch_rows for field in row["difference_fields"])
    require(dict(sorted(by_field.items())) == semantic["by_field"], "Mismatch-field counts differ from summary")

    impact = summary["hard_extracted_gold_impact"]
    filtered = [row for row in pairs if row["hard_extracted_decision"] == "FILTERED"]
    survived = [row for row in pairs if row["hard_extracted_decision"] == "KEPT"]
    require(len(filtered) == impact["filtered"] and len(survived) == impact["survived"],
            "Hard Gold-pair conservation mismatch")
    require(len(filtered) + len(survived) == impact["gold_pairs"], "Hard Gold-pair total mismatch")
    lost_queries = {row["query_id"] for row in transitions if row["hard_extracted_lost_all_gold"]}
    require(lost_queries == set(impact["all_gold_lost_query_ids"]), "All-Gold-lost query list mismatch")

    priority = [row for row in chunks if row["priority_all_gold_lost_review"]]
    require(len(priority) == impact["priority_unique_chunks"], "Priority unique-chunk count mismatch")
    require(Counter(row["review_status"] for row in priority) == Counter(impact["priority_review_status"]),
            "Priority review-status mismatch")

    require(tests["candidate_answerable_queries"] == scope["candidate_answerable_queries"],
            "Statistical-test query count mismatch")
    test_rows = tests["primary_family"] + tests["secondary_family"]
    for row in test_rows:
        require(0 <= row["p_value_raw"] <= 1 and 0 <= row["p_value_holm"] <= 1,
                f"Invalid p-value: {row['comparison']}/{row['metric']}")
        ci = bootstrap_ci(row)
        require(isinstance(ci, list) and len(ci) == 2 and ci[0] <= ci[1],
                f"Invalid bootstrap CI: {row['comparison']}/{row['metric']}")

    output_hashes = data["manifest"].get("output_sha256", {})
    for name, expected in output_hashes.items():
        path = folder / name
        require(path.is_file(), f"Manifest output missing: {name}")
        require(hashlib.sha256(path.read_bytes()).hexdigest() == expected,
                f"Manifest output hash mismatch: {name}")

    print("\n=== RQ1b Error Analysis Validation ===")
    print(f"Unique chunks: {len(chunks)}")
    print(f"Semantic mismatches: {len(mismatch_rows)}")
    print("Mismatch fields:", dict(sorted(by_field.items())))
    print(f"Gold pairs: {len(pairs)} | survived Hard Extracted: {len(survived)} | filtered: {len(filtered)}")
    print(f"All-Gold-lost queries: {len(lost_queries)}")
    print(f"Priority unique chunks: {len(priority)}")
    print(f"Paired statistical queries: {tests['candidate_answerable_queries']}")
    print("Validation: PASS")
    return {
        "mismatch_rows": mismatch_rows,
        "by_field": by_field,
        "filtered_pairs": filtered,
        "priority_rows": priority,
        "lost_queries": lost_queries,
    }


def plot_error_mismatch_overview(d: dict, v: dict, out: Path) -> None:
    total = d["summary"]["scope"]["unique_chunks"]
    mismatch = len(v["mismatch_rows"])
    fig, axes = plt.subplots(1, 2, figsize=(10, 5.5))
    fig.subplots_adjust(left=.10, right=.97, bottom=.20, top=.78, wspace=.38)
    fig.suptitle("RQ1b Gold–Extracted Provenance Mismatches", y=.97, fontsize=16, fontweight="bold")
    fig.text(.5, .88, f"Semantic comparison across {total} unique frozen-pool chunks", ha="center", fontsize=10)
    bars = axes[0].bar(["No mismatch", "Mismatch"], [total-mismatch, mismatch], color=[GREEN, RED])
    axes[0].bar_label(bars, labels=[f"{x}\n{x/total:.1%}" for x in (total-mismatch, mismatch)], padding=4)
    axes[0].set_ylabel("Unique chunks")
    fields = list(v["by_field"])
    values = [v["by_field"][field] for field in fields]
    bars = axes[1].barh(fields, values, color="#1565C0")
    axes[1].bar_label(bars, padding=4)
    axes[1].invert_yaxis()
    axes[1].set_xlabel("Chunks with field mismatch")
    for ax in axes:
        ax.spines[["top", "right"]].set_visible(False)
        ax.set_axisbelow(True)
        ax.grid(axis="y", color="#E6E6E6", linewidth=.6)
    fig.text(.10, .04, "Field counts overlap: one chunk may differ in both evidence_periods and statement_type.", fontsize=9)
    save(fig, out, "10_rq1b_provenance_mismatch_overview")


def plot_error_mechanisms(d: dict, v: dict, out: Path) -> None:
    counts = mechanism_counts(d["summary"]["semantic_mismatch"])
    ordered = sorted(counts.items(), key=lambda item: (item[1], item[0]))
    fig, ax = canvas("Observed / Reproduced Provenance Failure Mechanisms",
                     f"Post-hoc analysis of {len(v['mismatch_rows'])} mismatched unique chunks",
                     "Counts overlap. Labels describe observed or current-implementation-reproduced mechanisms;\n"
                     "they do not prove the historical generation-time cause without a trace.")
    bars = ax.barh([name.replace("_", " ").title() for name, _ in ordered],
                   [count for _, count in ordered], color="#5C6BC0")
    ax.bar_label(bars, padding=4)
    ax.set_xlabel("Unique chunks carrying the mechanism label")
    ax.grid(axis="x", color="#E6E6E6", linewidth=.6)
    ax.grid(axis="y", visible=False)
    ax.margins(x=.12)
    save(fig, out, "11_rq1b_failure_mechanisms")


def plot_error_hard_impact(d: dict, v: dict, out: Path) -> None:
    impact = d["summary"]["hard_extracted_gold_impact"]
    answerable = d["summary"]["scope"]["candidate_answerable_queries"]
    lost = impact["queries_losing_all_gold"]
    fig, axes = plt.subplots(1, 2, figsize=(10, 5.5))
    fig.subplots_adjust(left=.10, right=.97, bottom=.20, top=.78, wspace=.38)
    fig.suptitle("Hard Extracted — Ranking Consequences", y=.97, fontsize=16, fontweight="bold")
    fig.text(.5, .88, "Gold evidence preservation under machine-extracted provenance", ha="center", fontsize=10)
    values = [impact["survived"], impact["filtered"]]
    bars = axes[0].bar(["Survived", "Filtered"], values, color=[GREEN, RED])
    axes[0].bar_label(bars, labels=[f"{x}\n{x/sum(values):.1%}" for x in values],
                      label_type="center", color="white", fontsize=11)
    axes[0].set_title("Gold query–candidate pairs")
    query_values = [answerable-lost, lost]
    bars = axes[1].bar(["At least one Gold kept", "All Gold lost"], query_values, color=[GREEN, RED])
    axes[1].bar_label(bars, labels=[f"{x}\n{x/answerable:.1%}" for x in query_values],
                      label_type="center", color="white", fontsize=11)
    axes[1].set_title("Candidate-answerable queries")
    axes[1].tick_params(axis="x", labelrotation=12)
    for ax in axes:
        ax.spines[["top", "right"]].set_visible(False)
        ax.set_axisbelow(True)
        ax.grid(axis="y", color="#E6E6E6", linewidth=.6)
    fig.text(.10, .04, "Hard filtering has no fallback: a required-field mismatch can remove a Gold candidate entirely.", fontsize=9)
    save(fig, out, "12_rq1b_hard_extracted_impact")


def plot_error_primary_degradation(d: dict, v: dict, out: Path) -> None:
    tests = d["tests"]["primary_family"]
    comparisons = (
        ("hard_gold_to_extracted", "Hard Gold − Extracted", "#1565C0"),
        ("soft_gold_to_extracted", "Soft Gold − Extracted", "#F57C00"),
    )
    metric_order = ("rr", "ndcg_at_5", "hit_at_1", "hit_at_5", "recall_at_5")
    labels = ("MRR", "nDCG@5", "Hit@1", "Hit@5", "Recall@5")
    lookup = {(row["comparison"], row["metric"]): row for row in tests}
    fig, ax = canvas("RQ1b Degradation from Gold to Extracted Provenance",
                     f"Paired candidate-conditional analysis (n={d['tests']['candidate_answerable_queries']})",
                     "Error bars are unadjusted 95% paired bootstrap CIs. Significance markers use Holm-adjusted p-values.\n"
                     "Positive values indicate lower performance under Extracted provenance.")
    width = .34
    for offset, (comparison, name, color) in zip((-.18, .18), comparisons):
        rows = [lookup[comparison, metric] for metric in metric_order]
        means = [row["mean_paired_difference_a_minus_b"] for row in rows]
        cis = [bootstrap_ci(row) for row in rows]
        lower = [mean-ci[0] for mean, ci in zip(means, cis)]
        upper = [ci[1]-mean for mean, ci in zip(means, cis)]
        positions = [index+offset for index in range(len(metric_order))]
        bars = ax.bar(positions, means, width, color=color, label=name,
                      yerr=[lower, upper], capsize=3, error_kw={"linewidth": .8})
        for bar, row, mean in zip(bars, rows, means):
            marker = "*" if row["p_value_holm"] < .05 else "ns"
            ax.text(bar.get_x()+bar.get_width()/2, max(bar.get_height(), 0)+.018,
                    f"{mean:.3f}\n{marker}", ha="center", va="bottom", fontsize=8)
    ax.axhline(0, color="black", linewidth=.8)
    ax.set_xticks(range(len(labels)), labels)
    ax.set_ylabel("Mean paired degradation")
    ax.legend(loc="upper center", bbox_to_anchor=(.5, 1.19), ncol=2, frameon=False)
    ax.margins(y=.25)
    save(fig, out, "13_rq1b_gold_to_extracted_degradation")


def plot_error_filtered_gold_fields(d: dict, v: dict, out: Path) -> None:
    counts = Counter(field for row in v["filtered_pairs"] for field in row["hard_extracted_failed_fields"])
    ordered = sorted(counts.items(), key=lambda item: (item[1], item[0]))
    fig, ax = canvas("Why Hard Extracted Filtered Gold Evidence",
                     f"{len(v['filtered_pairs'])} filtered Gold query–candidate pairs",
                     "Required-field failure counts overlap; one Gold pair may fail multiple fields.")
    bars = ax.barh([field.replace("_", " ").title() for field, _ in ordered],
                   [count for _, count in ordered], color=RED)
    ax.bar_label(bars, padding=4)
    ax.set_xlabel("Filtered Gold pairs failing the field")
    ax.grid(axis="x", color="#E6E6E6", linewidth=.6)
    ax.grid(axis="y", visible=False)
    ax.margins(x=.15)
    save(fig, out, "14_rq1b_filtered_gold_failed_fields")


def plot_error_priority_mechanisms(d: dict, v: dict, out: Path) -> None:
    counts = Counter(item["label"] for row in v["priority_rows"] for item in mechanism_items(row))
    ordered = sorted(counts.items(), key=lambda item: (item[1], item[0]))
    fig, ax = canvas("Priority Error Cases — Mechanism Profile",
                     f"{len(v['priority_rows'])} unique chunks from queries that lost all Gold under Hard Extracted",
                     "Counts overlap. This is a consequence-focused subset, not a corpus prevalence distribution.\n"
                     "Labels describe observed or current-implementation-reproduced mechanisms, not established historical generation-time causes.")
    bars = ax.barh([name.replace("_", " ").title() for name, _ in ordered],
                   [count for _, count in ordered], color="#7E57C2")
    ax.bar_label(bars, padding=4)
    ax.set_xlabel("Priority unique chunks carrying the mechanism label")
    ax.grid(axis="x", color="#E6E6E6", linewidth=.6)
    ax.grid(axis="y", visible=False)
    ax.margins(x=.18)
    save(fig, out, "15_rq1b_priority_mechanisms")


def plot_error_analysis(folder: Path, output_dir: Path | None = None) -> None:
    """Validate and plot the RQ1b error-analysis artifact without changing it."""
    before = {name: hashlib.sha256((folder/name).read_bytes()).hexdigest() for name in ERROR_FILES}
    data = load_error_analysis_folder(folder)
    validated = validate_error_analysis(data, folder)
    out = (output_dir or folder/"figures").resolve()
    out.mkdir(parents=True, exist_ok=True)
    for function in (plot_error_mismatch_overview, plot_error_mechanisms,
                     plot_error_hard_impact, plot_error_primary_degradation,
                     plot_error_filtered_gold_fields, plot_error_priority_mechanisms):
        function(data, validated, out)
    after = {name: hashlib.sha256((folder/name).read_bytes()).hexdigest() for name in ERROR_FILES}
    require(before == after, "Error-analysis input files changed during visualization")
    print("Error-analysis input SHA256 unchanged: PASS")
    print("Error-analysis figures:", out)


def main() -> None:
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--evaluation-dir',type=Path,
                        help='Folder containing the four ranking-evaluation files')
    parser.add_argument('--error-analysis-dir',type=Path,
                        help='Folder containing the frozen RQ1b error-analysis artifact')
    parser.add_argument('--output-dir',type=Path,
                        help='Output folder; only valid when plotting one input folder')
    args=parser.parse_args()
    plt.rcParams.update({'font.family':'sans-serif','font.sans-serif':['Arial','Liberation Sans','DejaVu Sans'],
                         'font.size':11,'pdf.fonttype':42,'ps.fonttype':42,'axes.facecolor':'white'})
    require(args.evaluation_dir is not None or args.error_analysis_dir is not None,
            'Provide --evaluation-dir and/or --error-analysis-dir')
    require(not (args.output_dir and args.evaluation_dir and args.error_analysis_dir),
            '--output-dir is ambiguous when both input folders are provided')
    if args.evaluation_dir is not None:
        folder=args.evaluation_dir.resolve()
        before={f:hashlib.sha256((folder/f).read_bytes()).hexdigest() for f in FILES}
        data=load_evaluation_folder(folder)
        validated=validate_evaluation(data)
        console_analysis(data,validated)
        out=(args.output_dir or folder/'figures').resolve()
        out.mkdir(parents=True,exist_ok=True)
        for function in (plot_main_ranking,plot_improvement_over_bm25,plot_candidate_coverage,
                         plot_hard_diagnostics,plot_soft_movement,plot_provenance_relevance,
                         plot_soft_rank_changes,plot_q084_case,plot_all_vs_conditional):
            function(data,validated,out)
        after={f:hashlib.sha256((folder/f).read_bytes()).hexdigest() for f in FILES}
        require(before==after,'Input files changed during visualization')
        print('Input SHA256 unchanged: PASS\nFigures:',out)
    if args.error_analysis_dir is not None:
        plot_error_analysis(args.error_analysis_dir.resolve(), args.output_dir)


if __name__ == '__main__':
    main()
