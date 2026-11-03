"""Plot RQ2 metric outputs without computing or modifying benchmark results.

The plotting functions consume the interface returned by
``aggregate_rq2_metrics``. Running this file without ``--input`` creates only
clearly watermarked synthetic illustrations; it never opens RQ2 Gold files.
"""

from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path
from typing import Any

import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter


COLORS = ("#2563EB", "#F59E0B", "#059669", "#7C3AED", "#DC2626")
POPULATION_LABELS = {
    "ALL_ELIGIBLE": "Tất cả truy vấn hợp lệ",
    "POOL_SUFFICIENT_ONLY": "Chỉ truy vấn đủ bằng chứng trong pool",
}
ILLUSTRATIVE_BANNER = (
    "MINH HỌA DỮ LIỆU TỔNG HỢP — KHÔNG PHẢI KẾT QUẢ RQ2"
)


def _configure_style() -> None:
    plt.rcParams.update(
        {
            "font.family": "DejaVu Sans",
            "font.size": 10,
            "axes.titleweight": "bold",
            "axes.spines.top": False,
            "axes.spines.right": False,
            "figure.facecolor": "white",
            "axes.facecolor": "#FAFAFA",
        }
    )


def _normalize_results(payload: Any) -> list[dict[str, Any]]:
    results = payload if isinstance(payload, list) else [payload]
    if not results or not all(isinstance(result, dict) for result in results):
        raise ValueError("Input must be one metric-result object or a non-empty list")
    required = {"per_query_metrics", "aggregate_metrics", "pool_diagnostics"}
    for index, result in enumerate(results, 1):
        missing = required - set(result)
        if missing:
            raise ValueError(f"Result {index} is missing fields: {sorted(missing)}")
    return results


def _method_name(result: dict[str, Any]) -> str:
    aggregate = result["aggregate_metrics"]
    if aggregate:
        return str(aggregate[0]["method"])
    per_query = result["per_query_metrics"]
    if per_query:
        return str(per_query[0]["method"])
    raise ValueError("Cannot determine method from an empty result")


def _finish(fig: plt.Figure, output_path: Path, *, illustrative: bool) -> None:
    if illustrative:
        fig.text(
            0.5,
            0.012,
            ILLUSTRATIVE_BANNER,
            ha="center",
            va="bottom",
            color="#B91C1C",
            fontsize=9,
            fontweight="bold",
        )
    output_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output_path, dpi=180, bbox_inches="tight")
    plt.close(fig)


def plot_coverage_at_k(
    results: list[dict[str, Any]], output_path: Path, *, illustrative: bool
) -> None:
    """Plot macro Evidence-unit Coverage@k for both report populations."""
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.8), sharey=True)
    for axis, population in zip(axes, POPULATION_LABELS, strict=True):
        for color, result in zip(COLORS, results):
            rows = sorted(
                (
                    row
                    for row in result["aggregate_metrics"]
                    if row["population"] == population
                ),
                key=lambda row: row["k"],
            )
            if not rows:
                continue
            axis.plot(
                [row["k"] for row in rows],
                [row["macro_coverage_at_k"] for row in rows],
                marker="o",
                linewidth=2.2,
                color=color,
                label=_method_name(result),
            )
        axis.set_title(POPULATION_LABELS[population])
        axis.set_xlabel("Độ sâu xếp hạng k")
        axis.set_ylim(-0.03, 1.03)
        axis.yaxis.set_major_formatter(PercentFormatter(1.0))
        axis.grid(axis="y", alpha=0.25)
    axes[0].set_ylabel("Macro Evidence-unit Coverage@k")
    axes[1].legend(frameon=False, loc="lower right")
    fig.suptitle("RQ2 — Tỷ lệ đơn vị bằng chứng được bao phủ đầy đủ", fontsize=14)
    fig.tight_layout(rect=(0, 0.05, 1, 0.94))
    _finish(fig, output_path, illustrative=illustrative)


def plot_sufficiency_at_k(
    results: list[dict[str, Any]], output_path: Path, *, illustrative: bool
) -> None:
    """Plot the proportion of queries covering all required units at k."""
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.8), sharey=True)
    for axis, population in zip(axes, POPULATION_LABELS, strict=True):
        for color, result in zip(COLORS, results):
            rows = sorted(
                (
                    row
                    for row in result["aggregate_metrics"]
                    if row["population"] == population
                ),
                key=lambda row: row["k"],
            )
            if not rows:
                continue
            axis.plot(
                [row["k"] for row in rows],
                [row["sufficiency_rate_at_k"] for row in rows],
                marker="s",
                linewidth=2.2,
                color=color,
                label=_method_name(result),
            )
        axis.set_title(POPULATION_LABELS[population])
        axis.set_xlabel("Độ sâu xếp hạng k")
        axis.set_ylim(-0.03, 1.03)
        axis.yaxis.set_major_formatter(PercentFormatter(1.0))
        axis.grid(axis="y", alpha=0.25)
    axes[0].set_ylabel("Sufficiency Rate@k")
    axes[1].legend(frameon=False, loc="lower right")
    fig.suptitle("RQ2 — Tỷ lệ truy vấn có đủ toàn bộ bằng chứng", fontsize=14)
    fig.tight_layout(rect=(0, 0.05, 1, 0.94))
    _finish(fig, output_path, illustrative=illustrative)


def plot_pool_sufficiency(
    results: list[dict[str, Any]], output_path: Path, *, illustrative: bool
) -> None:
    """Plot candidate-generation sufficiency, which is ranking-independent."""
    first = results[0]["pool_diagnostics"]
    signature = (
        first["query_count"],
        first["pool_sufficient_query_count"],
        first["pool_insufficient_query_count"],
    )
    for result in results[1:]:
        diagnostics = result["pool_diagnostics"]
        other = (
            diagnostics["query_count"],
            diagnostics["pool_sufficient_query_count"],
            diagnostics["pool_insufficient_query_count"],
        )
        if other != signature:
            raise ValueError("Pool diagnostics must be identical across ranking methods")

    sufficient = signature[1]
    insufficient = signature[2]
    total = signature[0]
    rate = sufficient / total if total else 0.0
    fig, axis = plt.subplots(figsize=(8.5, 4.8))
    axis.barh([0], [sufficient], color="#059669", height=0.42, label="Pool sufficient")
    axis.barh(
        [0],
        [insufficient],
        left=[sufficient],
        color="#D1D5DB",
        height=0.42,
        label="Pool insufficient",
    )
    axis.text(
        sufficient / 2 if sufficient else 0,
        0,
        f"{sufficient} truy vấn",
        ha="center",
        va="center",
        color="white" if sufficient else "black",
        fontweight="bold",
    )
    if insufficient:
        axis.text(
            sufficient + insufficient / 2,
            0,
            f"{insufficient} truy vấn",
            ha="center",
            va="center",
            color="#374151",
            fontweight="bold",
        )
    axis.set_xlim(0, max(total, 1))
    axis.set_yticks([])
    axis.set_xlabel("Số truy vấn")
    axis.set_title(
        f"RQ2 — Pool Sufficiency Rate = {rate:.1%}\n"
        "Toàn bộ frozen Top-30 có đủ support set cho mọi required unit?"
    )
    axis.legend(frameon=False, loc="lower center", ncol=2, bbox_to_anchor=(0.5, -0.28))
    fig.tight_layout(rect=(0, 0.08, 1, 1))
    _finish(fig, output_path, illustrative=illustrative)


def plot_first_sufficient_rank(
    results: list[dict[str, Any]], output_path: Path, *, illustrative: bool
) -> None:
    """Plot the distribution of earliest sufficient rank, retaining None."""
    methods: list[str] = []
    counters: list[Counter[int | None]] = []
    finite_ranks: set[int] = set()
    for result in results:
        method = _method_name(result)
        first_by_query: dict[str, int | None] = {}
        for row in result["per_query_metrics"]:
            first_by_query.setdefault(row["query_id"], row["first_sufficient_rank"])
        counter = Counter(first_by_query.values())
        methods.append(method)
        counters.append(counter)
        finite_ranks.update(rank for rank in counter if rank is not None)

    categories: list[int | None] = sorted(finite_ranks) + [None]
    labels = [str(rank) if rank is not None else "Không đạt" for rank in categories]
    x = list(range(len(categories)))
    width = 0.8 / max(len(methods), 1)
    fig, axis = plt.subplots(figsize=(10.5, 5.2))
    for index, (method, counter) in enumerate(zip(methods, counters)):
        offset = (index - (len(methods) - 1) / 2) * width
        axis.bar(
            [position + offset for position in x],
            [counter[rank] for rank in categories],
            width=width,
            color=COLORS[index % len(COLORS)],
            label=method,
        )
    axis.set_xticks(x, labels)
    axis.set_xlabel("First Sufficient Rank")
    axis.set_ylabel("Số truy vấn")
    axis.set_title("RQ2 — Vị trí sớm nhất mà toàn bộ bằng chứng đã đầy đủ")
    axis.grid(axis="y", alpha=0.25)
    axis.legend(frameon=False)
    fig.tight_layout(rect=(0, 0.05, 1, 1))
    _finish(fig, output_path, illustrative=illustrative)


def _illustrative_result(
    method: str,
    coverage_all: list[float],
    sufficiency_all: list[float],
    coverage_pool: list[float],
    sufficiency_pool: list[float],
    first_ranks: list[int | None],
) -> dict[str, Any]:
    ks = [1, 3, 5, 10]
    aggregate: list[dict[str, Any]] = []
    for population, coverage, sufficiency, count in (
        ("ALL_ELIGIBLE", coverage_all, sufficiency_all, 5),
        ("POOL_SUFFICIENT_ONLY", coverage_pool, sufficiency_pool, 3),
    ):
        for k, coverage_value, sufficiency_value in zip(
            ks, coverage, sufficiency, strict=True
        ):
            aggregate.append(
                {
                    "method": method,
                    "k": k,
                    "population": population,
                    "query_count": count,
                    "macro_coverage_at_k": coverage_value,
                    "sufficiency_rate_at_k": sufficiency_value,
                }
            )
    per_query = [
        {
            "query_id": f"DEMO_Q{index:02d}",
            "method": method,
            "k": 5,
            "first_sufficient_rank": rank,
        }
        for index, rank in enumerate(first_ranks, 1)
    ]
    return {
        "per_query_metrics": per_query,
        "aggregate_metrics": aggregate,
        "pool_diagnostics": {
            "query_count": 5,
            "pool_sufficient_query_count": 3,
            "pool_insufficient_query_count": 2,
            "pool_sufficiency_rate": 0.6,
            "per_query": [],
        },
    }


def build_illustrative_results() -> list[dict[str, Any]]:
    """Return rounded synthetic values used only to explain chart semantics."""
    return [
        _illustrative_result(
            "Phương pháp A",
            [0.20, 0.34, 0.45, 0.56],
            [0.00, 0.00, 0.20, 0.20],
            [0.30, 0.50, 0.66, 0.82],
            [0.00, 0.00, 0.33, 0.33],
            [3, None, 5, None, 8],
        ),
        _illustrative_result(
            "Phương pháp B",
            [0.24, 0.42, 0.55, 0.64],
            [0.00, 0.20, 0.20, 0.40],
            [0.36, 0.62, 0.78, 0.91],
            [0.00, 0.33, 0.33, 0.66],
            [2, 4, None, 7, None],
        ),
        _illustrative_result(
            "Phương pháp C",
            [0.28, 0.48, 0.60, 0.70],
            [0.00, 0.20, 0.40, 0.40],
            [0.42, 0.70, 0.86, 1.00],
            [0.00, 0.33, 0.66, 0.66],
            [2, 3, 5, None, None],
        ),
    ]


def render_all(
    results: list[dict[str, Any]], output_dir: Path, *, illustrative: bool
) -> None:
    _configure_style()
    suffix = "_illustrative" if illustrative else ""
    plot_coverage_at_k(
        results,
        output_dir / f"01_evidence_unit_coverage_at_k{suffix}.png",
        illustrative=illustrative,
    )
    plot_sufficiency_at_k(
        results,
        output_dir / f"02_sufficiency_at_k{suffix}.png",
        illustrative=illustrative,
    )
    plot_pool_sufficiency(
        results,
        output_dir / f"03_pool_sufficiency_rate{suffix}.png",
        illustrative=illustrative,
    )
    plot_first_sufficient_rank(
        results,
        output_dir / f"04_first_sufficient_rank{suffix}.png",
        illustrative=illustrative,
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--input",
        type=Path,
        help="Optional JSON object/list containing aggregate_rq2_metrics outputs.",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path(__file__).resolve().parent / "charts",
    )
    args = parser.parse_args()
    if args.input is None:
        results = build_illustrative_results()
        illustrative = True
    else:
        with args.input.open("r", encoding="utf-8") as handle:
            results = _normalize_results(json.load(handle))
        illustrative = False
    render_all(results, args.output_dir, illustrative=illustrative)


if __name__ == "__main__":
    main()
