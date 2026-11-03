"""Render reproducible charts from the completed RQ2 raw-metric artifacts."""

from __future__ import annotations

import csv
import json
from collections import Counter
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter


HERE = Path(__file__).resolve().parent
CHARTS = HERE / "charts"
COLORS = {
    "BM25": "#64748B",
    "HARD_EXTRACTED": "#DC2626",
    "SOFT_EXTRACTED": "#F59E0B",
    "HARD_SGSTR": "#2563EB",
    "SOFT_SGSTR": "#059669",
}
LABELS = {
    "BM25": "BM25",
    "HARD_EXTRACTED": "Hard Extracted",
    "SOFT_EXTRACTED": "Soft Extracted",
    "HARD_SGSTR": "Hard SG-STR",
    "SOFT_SGSTR": "Soft SG-STR",
}


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def read_jsonl(path: Path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def configure() -> None:
    plt.rcParams.update({
        "font.family": "DejaVu Sans", "font.size": 10,
        "axes.titleweight": "bold", "axes.spines.top": False,
        "axes.spines.right": False, "figure.facecolor": "white",
        "axes.facecolor": "#FAFAFA",
    })
    CHARTS.mkdir(parents=True, exist_ok=True)


def save(fig, stem: str) -> None:
    fig.savefig(CHARTS / f"{stem}.png", dpi=220, bbox_inches="tight")
    fig.savefig(CHARTS / f"{stem}.pdf", bbox_inches="tight")
    plt.close(fig)


def plot_lines(rows, field: str, ylabel: str, title: str, stem: str) -> None:
    fig, axis = plt.subplots(figsize=(9.5, 5.4))
    methods = list(COLORS)
    for method in methods:
        selected = sorted(
            (r for r in rows if r["method"] == method and r["population"] == "ALL_ELIGIBLE"),
            key=lambda r: r["k"],
        )
        axis.plot([r["k"] for r in selected], [r[field] for r in selected],
                  marker="o", linewidth=2.2, color=COLORS[method], label=LABELS[method])
    axis.set_xticks([1, 3, 5, 10, 30])
    axis.set_ylim(0, 0.62)
    axis.yaxis.set_major_formatter(PercentFormatter(1.0))
    axis.set_xlabel("Độ sâu xếp hạng k")
    axis.set_ylabel(ylabel)
    axis.set_title(title)
    axis.grid(axis="y", alpha=0.25)
    axis.legend(frameon=False, ncol=2)
    fig.tight_layout()
    save(fig, stem)


def plot_deltas(rows) -> None:
    methods = [m for m in COLORS if m != "BM25"]
    ks = [1, 3, 5, 10, 30]
    fig, axes = plt.subplots(1, 2, figsize=(13, 5), sharex=True)
    for axis, field, title in (
        (axes[0], "delta_macro_coverage_vs_bm25", "Δ Macro Coverage so với BM25"),
        (axes[1], "delta_sufficiency_rate_vs_bm25", "Δ Sufficiency Rate so với BM25"),
    ):
        for method in methods:
            selected = sorted(
                (r for r in rows if r["method"] == method and r["population"] == "ALL_ELIGIBLE"),
                key=lambda r: r["k"],
            )
            axis.plot(ks, [r[field] for r in selected], marker="o", linewidth=2,
                      color=COLORS[method], label=LABELS[method])
        axis.axhline(0, color="#111827", linewidth=1)
        axis.yaxis.set_major_formatter(PercentFormatter(1.0))
        axis.set_xticks(ks)
        axis.set_xlabel("k")
        axis.set_title(title)
        axis.grid(axis="y", alpha=0.25)
    axes[0].set_ylabel("Chênh lệch tuyệt đối")
    axes[1].legend(frameon=False, fontsize=9)
    fig.suptitle("RQ2 — Ảnh hưởng của reranking so với BM25", fontsize=14, fontweight="bold")
    fig.tight_layout()
    save(fig, "03_delta_vs_bm25")


def plot_transitions(rows) -> None:
    methods = [m for m in COLORS if m != "BM25"]
    ks = [1, 3, 5, 10, 30]
    fig, axes = plt.subplots(2, 2, figsize=(12.5, 8), sharex=True, sharey=True)
    for axis, method in zip(axes.flat, methods, strict=True):
        selected = sorted(
            (r for r in rows if r["method"] == method and r["population"] == "ALL_ELIGIBLE"),
            key=lambda r: r["k"],
        )
        x = range(len(ks))
        axis.bar([i - 0.18 for i in x], [r["newly_sufficient_vs_bm25"] for r in selected],
                 width=0.36, color="#059669", label="Mới đủ")
        axis.bar([i + 0.18 for i in x], [r["lost_sufficient_vs_bm25"] for r in selected],
                 width=0.36, color="#DC2626", label="Bị mất")
        axis.set_xticks(list(x), ks)
        axis.set_title(LABELS[method])
        axis.grid(axis="y", alpha=0.2)
    axes[0, 0].set_ylabel("Số query")
    axes[1, 0].set_ylabel("Số query")
    axes[1, 0].set_xlabel("k")
    axes[1, 1].set_xlabel("k")
    axes[0, 1].legend(frameon=False)
    fig.suptitle("RQ2 — Query chuyển trạng thái sufficient so với BM25", fontsize=14, fontweight="bold")
    fig.tight_layout()
    save(fig, "04_sufficiency_transitions")


def plot_first_rank(per_query, manifest) -> None:
    methods = list(COLORS)
    fig, axes = plt.subplots(1, 2, figsize=(13, 5.2))
    data = []
    for method in methods:
        values = {
            row["query_id"]: row["first_sufficient_rank"]
            for row in per_query if row["method"] == method
        }
        data.append([rank for rank in values.values() if rank is not None])
    axes[0].boxplot(data, tick_labels=[LABELS[m] for m in methods], showmeans=True)
    axes[0].tick_params(axis="x", rotation=25)
    axes[0].set_ylabel("First Sufficient Rank")
    axes[0].set_title("Phân bố FSR trên query đạt sufficient")
    axes[0].grid(axis="y", alpha=0.25)
    summary = manifest["first_sufficient_rank_summary"]
    sufficient = [summary[m]["sufficient_query_count"] for m in methods]
    insufficient = [summary[m]["insufficient_query_count"] for m in methods]
    x = range(len(methods))
    axes[1].bar(x, sufficient, color=[COLORS[m] for m in methods], label="Đạt sufficient")
    axes[1].bar(x, insufficient, bottom=sufficient, color="#D1D5DB", label="Không đạt")
    axes[1].set_xticks(list(x), [LABELS[m] for m in methods], rotation=25, ha="right")
    axes[1].set_ylabel("Số query")
    axes[1].set_title("Phạm vi mẫu số của FSR")
    axes[1].legend(frameon=False)
    fig.suptitle("RQ2 — First Sufficient Rank", fontsize=14, fontweight="bold")
    fig.tight_layout()
    save(fig, "05_first_sufficient_rank")


def plot_pool(pool) -> None:
    sufficient = pool["pool_sufficient_query_count"]
    insufficient = pool["pool_insufficient_query_count"]
    fig, axis = plt.subplots(figsize=(8, 4.3))
    axis.barh([0], [sufficient], color="#059669", height=0.45, label="Pool sufficient")
    axis.barh([0], [insufficient], left=[sufficient], color="#D1D5DB", height=0.45,
              label="Pool insufficient")
    axis.text(sufficient / 2, 0, str(sufficient), ha="center", va="center",
              color="white", fontweight="bold")
    axis.text(sufficient + insufficient / 2, 0, str(insufficient), ha="center", va="center",
              color="#374151", fontweight="bold")
    axis.set_xlim(0, pool["query_count"])
    axis.set_yticks([])
    axis.set_xlabel("Số query")
    axis.set_title(f"RQ2 — Frozen Top-30 Pool Sufficiency: {pool['pool_sufficiency_rate']:.2%}")
    axis.legend(frameon=False, ncol=2, loc="lower center", bbox_to_anchor=(0.5, -0.32))
    fig.tight_layout()
    save(fig, "06_pool_sufficiency")


def main() -> None:
    configure()
    aggregate = read_json(HERE / "raw_aggregate_metrics.json")
    per_query = read_jsonl(HERE / "raw_per_query_metrics.jsonl")
    pool = read_json(HERE / "raw_pool_diagnostics.json")
    manifest = read_json(HERE / "raw_metrics_manifest.json")
    expected = list(COLORS)
    if manifest["methods"] != expected:
        raise RuntimeError(f"Unexpected methods: {manifest['methods']}")
    plot_lines(aggregate, "macro_coverage_at_k", "Macro Coverage@k",
               "RQ2 — Evidence Unit Coverage@k", "01_macro_coverage_at_k")
    plot_lines(aggregate, "sufficiency_rate_at_k", "Sufficiency Rate@k",
               "RQ2 — Query Sufficiency@k", "02_query_sufficiency_at_k")
    plot_deltas(aggregate)
    plot_transitions(aggregate)
    plot_first_rank(per_query, manifest)
    plot_pool(pool)
    outputs = sorted(path.name for path in CHARTS.iterdir() if path.suffix in {".png", ".pdf"})
    (CHARTS / "CHARTS.md").write_text(
        "# RQ2 raw metric charts\n\n"
        "Các biểu đồ được sinh trực tiếp từ raw metric artifacts; không đọc PDF hoặc source eligibility.\n\n"
        + "\n".join(f"- `{name}`" for name in outputs) + "\n",
        encoding="utf-8",
    )


if __name__ == "__main__":
    main()
