from __future__ import annotations

import csv
import hashlib
import json
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np


HERE = Path(__file__).resolve().parent
INPUT = HERE / "optimization_results.csv"


def load_rows() -> list[dict[str, str]]:
    with INPUT.open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def f(row: dict[str, str], key: str) -> float:
    return float(row[key])


def optimization_history(rows: list[dict[str, str]]) -> None:
    trials = [row for row in rows if row["stage"] in {"coarse", "fine"}]
    correct = np.array([f(row, "correct_accepted_rate") for row in trials])
    wrong = np.array([f(row, "wrong_accepted_rate") for row in trials])
    precision = np.array([f(row, "accepted_precision") for row in trials])
    safe = wrong <= 0.01 + 1e-12
    safe_objective = np.where(safe, correct, -1.0)
    best_so_far = np.maximum.accumulate(safe_objective)
    best_so_far[best_so_far < 0] = np.nan
    split = sum(row["stage"] == "coarse" for row in trials)

    fig, ax = plt.subplots(figsize=(12, 6.4))
    x = np.arange(1, len(trials) + 1)
    scatter = ax.scatter(x, correct * 100, c=wrong * 100, cmap="magma_r", s=11,
                         alpha=0.62, linewidths=0, label="Trial")
    ax.plot(x, best_so_far * 100, color="#1565C0", linewidth=2.2,
            label="Best safe correct-accepted rate")
    ax.axvline(split + 0.5, color="#455A64", linestyle="--", linewidth=1.2)
    ax.text(split + 8, 99.1, "Fine search", color="#455A64", va="top")
    ax.set(title="E1 Weight Optimization History",
           xlabel="Trial order (coarse grid followed by fine search)",
           ylabel="Correct accepted records (%)")
    ax.grid(axis="y", alpha=0.22)
    ax.legend(loc="lower right")
    cbar = fig.colorbar(scatter, ax=ax, pad=0.015)
    cbar.set_label("Wrong accepted records (%)")
    fig.tight_layout()
    fig.savefig(HERE / "e1_optimization_history.png", dpi=220, bbox_inches="tight")
    plt.close(fig)


def risk_coverage(rows: list[dict[str, str]]) -> None:
    trials = [row for row in rows if row["stage"] == "decision"]
    points = sorted(
        [(f(row, "acceptance_rate"), 1.0 - f(row, "accepted_precision"),
          f(row, "threshold"), f(row, "margin")) for row in trials],
        key=lambda item: (item[0], item[1]),
    )
    # At an equal coverage retain the lowest observed selective risk.
    frontier = []
    for coverage in sorted({item[0] for item in points}):
        candidates = [item for item in points if abs(item[0] - coverage) < 1e-12]
        frontier.append(min(candidates, key=lambda item: item[1]))

    fig, ax = plt.subplots(figsize=(8.6, 6.4))
    all_scatter = ax.scatter([p[0] * 100 for p in points], [p[1] * 100 for p in points],
                             c=[p[2] for p in points], cmap="viridis", s=65,
                             alpha=0.50, edgecolor="white", linewidth=0.5,
                             label="Threshold-margin configurations")
    ax.plot([p[0] * 100 for p in frontier], [p[1] * 100 for p in frontier],
            marker="o", color="#D32F2F", linewidth=2.0, markersize=5,
            label="Lowest observed risk at each coverage")
    ax.axhline(1.0, color="#455A64", linestyle="--", linewidth=1.1,
               label="1% safety limit")
    ax.set(title="E1 Risk–Coverage Curve",
           xlabel="Coverage / acceptance rate (%)",
           ylabel="Selective risk among accepted records (%)")
    ax.grid(alpha=0.22)
    ax.legend(loc="upper left")
    cbar = fig.colorbar(all_scatter, ax=ax, pad=0.015)
    cbar.set_label("Total-score threshold")
    fig.tight_layout()
    fig.savefig(HERE / "e1_risk_coverage_curve.png", dpi=220, bbox_inches="tight")
    plt.close(fig)


def threshold_margin_heatmap(rows: list[dict[str, str]]) -> None:
    trials = [row for row in rows if row["stage"] == "decision"]
    thresholds = sorted({f(row, "threshold") for row in trials})
    margins = sorted({f(row, "margin") for row in trials})
    lookup = {(f(row, "threshold"), f(row, "margin")): row for row in trials}
    correct = np.array([[f(lookup[(threshold, margin)], "correct_accepted_rate") * 100
                         for margin in margins] for threshold in thresholds])
    risk = np.array([[(1.0 - f(lookup[(threshold, margin)], "accepted_precision")) * 100
                      for margin in margins] for threshold in thresholds])

    fig, axes = plt.subplots(1, 2, figsize=(13.2, 5.3), constrained_layout=True)
    for ax, matrix, title, cmap in (
        (axes[0], correct, "Correct accepted rate (%)", "Blues"),
        (axes[1], risk, "Selective risk (%)", "Reds"),
    ):
        image = ax.imshow(matrix, cmap=cmap, aspect="auto", origin="lower")
        ax.set_xticks(range(len(margins)), [f"{value:.2f}" for value in margins])
        ax.set_yticks(range(len(thresholds)), [f"{value:.2f}" for value in thresholds])
        ax.set_xlabel("Unique-margin minimum")
        ax.set_ylabel("Total-score threshold")
        ax.set_title(title)
        for i in range(len(thresholds)):
            for j in range(len(margins)):
                color = "white" if matrix[i, j] > (matrix.min() + matrix.max()) / 2 else "black"
                ax.text(j, i, f"{matrix[i, j]:.2f}", ha="center", va="center",
                        fontsize=8.5, color=color)
        fig.colorbar(image, ax=ax, shrink=0.88)
    fig.suptitle("E1 Threshold–Margin Sensitivity", fontsize=15)
    fig.savefig(HERE / "e1_threshold_margin_heatmap.png", dpi=220, bbox_inches="tight")
    plt.close(fig)


def main() -> None:
    rows = load_rows()
    optimization_history(rows)
    risk_coverage(rows)
    threshold_margin_heatmap(rows)
    manifest_path = HERE / "run_manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8")) if manifest_path.exists() else {}
    manifest.setdefault("outputs", {})
    for name in ("optimization_results.csv", "best_config.json", "E1_OPTIMIZATION_REPORT.md",
                 "e1_optimization_history.png", "e1_risk_coverage_curve.png",
                 "e1_threshold_margin_heatmap.png"):
        manifest["outputs"][name] = hashlib.sha256((HERE / name).read_bytes()).hexdigest()
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("Created 3 E1 optimization figures.")


if __name__ == "__main__":
    main()
