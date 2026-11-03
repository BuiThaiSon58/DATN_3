"""Plot verified-only RQ2 pool sufficiency at Top-30, Top-50, and Top-100."""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter


HERE = Path(__file__).resolve().parent
SUMMARY = HERE / "audit_summary.json"
OUTPUT = HERE / "audit_top30_top50_top100.png"


def main() -> None:
    summary = json.loads(SUMMARY.read_text(encoding="utf-8"))
    results = summary["verified_only_results"]
    depths = ["Top-30\nOfficial pool", "Top-50\nAudit", "Top-100\nAudit"]
    counts = [
        results["top30"]["sufficient_queries"],
        results["top50"]["sufficient_queries"],
        results["top100"]["sufficient_queries"],
    ]
    total = summary["population"]["eligible_queries"]
    rates = [count / total for count in counts]
    colors = ["#64748B", "#2563EB", "#059669"]

    plt.rcParams.update({
        "font.family": "DejaVu Sans",
        "font.size": 11,
        "axes.titleweight": "bold",
        "axes.spines.top": False,
        "axes.spines.right": False,
        "figure.facecolor": "white",
        "axes.facecolor": "#FAFAFA",
    })
    fig, axis = plt.subplots(figsize=(8.8, 5.6))
    bars = axis.bar(depths, rates, width=0.58, color=colors)

    for index, (bar, count, rate) in enumerate(zip(bars, counts, rates, strict=True)):
        axis.text(
            bar.get_x() + bar.get_width() / 2,
            rate + 0.015,
            f"{rate:.2%}\n({count}/{total} queries)",
            ha="center",
            va="bottom",
            fontweight="bold",
        )
        if index > 0:
            gain = count - counts[0]
            axis.text(
                bar.get_x() + bar.get_width() / 2,
                rate / 2,
                f"+{gain} queries",
                ha="center",
                va="center",
                color="white",
                fontweight="bold",
                fontsize=11,
            )

    axis.set_ylim(0, 0.72)
    axis.yaxis.set_major_formatter(PercentFormatter(1.0))
    axis.set_ylabel("Query Pool Sufficiency Rate")
    axis.set_title("RQ2 — Verified Pool Sufficiency by Candidate Depth", pad=14)
    axis.grid(axis="y", alpha=0.25)
    axis.set_axisbelow(True)
    fig.text(
        0.5,
        0.015,
        "Top-50/Top-100 are audit-only verified lower bounds; official metrics remain frozen at Top-30.",
        ha="center",
        color="#475569",
        fontsize=9.5,
    )
    fig.tight_layout(rect=(0, 0.05, 1, 1))
    fig.savefig(OUTPUT, dpi=240, bbox_inches="tight")
    plt.close(fig)
    print(OUTPUT)


if __name__ == "__main__":
    main()
