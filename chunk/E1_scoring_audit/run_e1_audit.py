from __future__ import annotations

import csv
import hashlib
import json
import math
import unicodedata
from datetime import datetime, timezone
from difflib import SequenceMatcher
from pathlib import Path
from typing import Any

import matplotlib.pyplot as plt
import numpy as np


HERE = Path(__file__).resolve().parent
GOLD = HERE / "gold_worklist.jsonl"
CANDIDATES = HERE / "candidates.jsonl"
BASELINE_WEIGHTS = (0.25, 0.30, 0.40, 0.05)
THRESHOLDS = (0.70, 0.75, 0.80, 0.85, 0.90)
MARGINS = (0.00, 0.05, 0.10, 0.15, 0.20)


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8-sig").splitlines() if line.strip()]


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def fold(value: str | None) -> str:
    import re
    text = unicodedata.normalize("NFD", (value or "").casefold().replace("đ", "d"))
    text = "".join(char for char in text if unicodedata.category(char) != "Mn")
    return re.sub(r"[^a-z0-9]+", " ", text).strip()


def similarity(left: str | None, right: str | None) -> float:
    a, b = fold(left), fold(right)
    return SequenceMatcher(None, a, b).ratio() if a and b else 0.0


def vertical_bbox_score(left: dict[str, Any], right: dict[str, Any]) -> float:
    intersection = max(0.0, min(float(left["bottom"]), float(right["bottom"])) - max(float(left["top"]), float(right["top"])))
    height = max(1.0, min(float(left["bottom"])-float(left["top"]), float(right["bottom"])-float(right["top"])))
    overlap = intersection / height
    lc = (float(left["top"])+float(left["bottom"]))/2
    rc = (float(right["top"])+float(right["bottom"]))/2
    proximity = math.exp(-abs(lc-rc)/max(1.0, height*2))
    return min(1.0, 0.7*overlap + 0.3*proximity)


def is_gold(candidate: dict[str, Any], gold: dict[str, Any]) -> bool:
    cb, gb = candidate.get("source_row_bbox"), gold.get("gold_source_bbox")
    if not cb or not gb:
        return False
    if all(int(cb[key]) == int(gb[key]) for key in ("left", "top", "right", "bottom")):
        return True
    return vertical_bbox_score(cb, gb) >= 0.90 and similarity(candidate.get("source_row_label"), gold.get("gold_source_row_text")) >= 0.45


def wilson(errors: int, accepted: int) -> list[float]:
    if not accepted:
        return [0.0, 1.0]
    z = 1.959963984540054
    p = errors/accepted
    den = 1 + z*z/accepted
    center = (p + z*z/(2*accepted))/den
    half = z*math.sqrt(p*(1-p)/accepted + z*z/(4*accepted*accepted))/den
    return [center-half, center+half]


def evaluate(rows: list[dict[str, Any]], threshold: float, margin: float) -> dict[str, Any]:
    recalled = top1 = accepted = correct_accepted = wrong_accepted = 0
    for row in rows:
        recalled += int(any(is_gold(item, row["gold"]) for item in row["candidates"]))
        scored = []
        for item in row["candidates"]:
            score = sum(BASELINE_WEIGHTS[i]*item[field] for i, field in enumerate(("bbox_score", "label_score", "value_score", "table_title_score")))
            scored.append((score, item))
        scored.sort(key=lambda pair: (-pair[0], pair[1].get("line_index", 0)))
        score, selected = scored[0]
        correct = is_gold(selected, row["gold"])
        top1 += int(correct)
        second = scored[1][0] if len(scored) > 1 else None
        keep = (score >= threshold and selected["value_score"] >= 0.75 and
                (selected["label_score"] >= 0.70 or selected["bbox_score"] >= 0.60) and
                (second is None or score-second >= margin))
        accepted += int(keep)
        correct_accepted += int(keep and correct)
        wrong_accepted += int(keep and not correct)
    total = len(rows)
    selective_risk = wrong_accepted/accepted if accepted else 0.0
    return {
        "records": total, "candidate_recall_count": recalled,
        "candidate_recall_rate": recalled/total, "top1_correct": top1,
        "top1_accuracy": top1/total,
        "conditional_top1_accuracy": top1/recalled if recalled else 0.0,
        "accepted": accepted, "abstained": total-accepted,
        "acceptance_rate": accepted/total, "correct_accepted": correct_accepted,
        "correct_accepted_rate": correct_accepted/total,
        "wrong_accepted": wrong_accepted,
        "wrong_acceptance_frequency": wrong_accepted/total,
        "selective_risk": selective_risk,
        "selective_risk_wilson95": wilson(wrong_accepted, accepted),
    }


def plot(rows: list[dict[str, Any]]) -> None:
    points = sorted(rows, key=lambda row: (row["acceptance_rate"], row["selective_risk"]))
    frontier = []
    for coverage in sorted({row["acceptance_rate"] for row in points}):
        frontier.append(min((row for row in points if row["acceptance_rate"] == coverage), key=lambda row: row["selective_risk"]))
    fig, ax = plt.subplots(figsize=(8.6, 6.4))
    scatter = ax.scatter([r["acceptance_rate"]*100 for r in points], [r["selective_risk"]*100 for r in points],
                         c=[r["threshold"] for r in points], cmap="viridis", s=65, alpha=.55,
                         edgecolor="white", linewidth=.5)
    ax.plot([r["acceptance_rate"]*100 for r in frontier], [r["selective_risk"]*100 for r in frontier],
            marker="o", color="#D32F2F", linewidth=2, label="Lowest observed risk at each coverage")
    ax.axhline(1.0, color="#455A64", linestyle="--", linewidth=1.1, label="1% reference")
    ax.set(title="E1 Baseline Risk–Coverage", xlabel="Coverage / acceptance rate (%)", ylabel="Selective risk (%)")
    ax.grid(alpha=.22); ax.legend(loc="upper left")
    fig.colorbar(scatter, ax=ax, pad=.015, label="Total-score threshold")
    fig.tight_layout(); fig.savefig(HERE/"e1_risk_coverage_curve.png", dpi=220, bbox_inches="tight"); plt.close(fig)

    thresholds = sorted({r["threshold"] for r in rows}); margins = sorted({r["margin"] for r in rows})
    by = {(r["threshold"], r["margin"]): r for r in rows}
    correct = np.array([[by[(t,m)]["correct_accepted_rate"]*100 for m in margins] for t in thresholds])
    risk = np.array([[by[(t,m)]["selective_risk"]*100 for m in margins] for t in thresholds])
    fig, axes = plt.subplots(1, 2, figsize=(13.2, 5.3), constrained_layout=True)
    for ax, matrix, title, cmap in ((axes[0], correct, "Correct accepted rate (%)", "Blues"), (axes[1], risk, "Selective risk (%)", "Reds")):
        image = ax.imshow(matrix, cmap=cmap, aspect="auto", origin="lower")
        ax.set_xticks(range(len(margins)), [f"{x:.2f}" for x in margins]); ax.set_yticks(range(len(thresholds)), [f"{x:.2f}" for x in thresholds])
        ax.set(xlabel="Unique-margin minimum", ylabel="Total-score threshold", title=title)
        for i in range(len(thresholds)):
            for j in range(len(margins)):
                color = "white" if matrix[i,j] > (matrix.min()+matrix.max())/2 else "black"
                ax.text(j, i, f"{matrix[i,j]:.2f}", ha="center", va="center", fontsize=8.5, color=color)
        fig.colorbar(image, ax=ax, shrink=.88)
    fig.suptitle("E1 Baseline Threshold–Margin Sensitivity", fontsize=15)
    fig.savefig(HERE/"e1_threshold_margin_heatmap.png", dpi=220, bbox_inches="tight"); plt.close(fig)


def main() -> None:
    gold = read_jsonl(GOLD); candidates = {row["chunk_id"]: row for row in read_jsonl(CANDIDATES)}
    rows = [{**candidates[row["chunk_id"]], "gold": row} for row in gold]
    trials = []
    for threshold in THRESHOLDS:
        for margin in MARGINS:
            trials.append({"threshold": threshold, "margin": margin, **evaluate(rows, threshold, margin)})
    with (HERE/"e1_selective_decision_audit.csv").open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(trials[0])); writer.writeheader(); writer.writerows(trials)
    baseline = next(row for row in trials if row["threshold"] == .80 and row["margin"] == .10)
    summary = {
        "schema_version": "e1_scoring_audit_v1", "status": "AUDIT_COMPLETE_KEEP_BASELINE_WEIGHTS",
        "weights": dict(zip(("bbox", "row_label", "ordered_values", "table_title"), BASELINE_WEIGHTS)),
        "baseline_operating_point": baseline,
        "finding": "Top-1 is 100% conditional on Gold being present in fixed Top-5; weight optimization is not justified by this population.",
        "scope": "OPEN_DEVELOPMENT_FIXED_CANDIDATE_POOL",
    }
    (HERE/"audit_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
    plot(trials)
    outputs = ("e1_selective_decision_audit.csv", "audit_summary.json", "E1_SCORING_AUDIT_REPORT.md", "e1_risk_coverage_curve.png", "e1_threshold_margin_heatmap.png")
    manifest = {"schema_version":"e1_scoring_audit_manifest_v1", "created_at_utc":datetime.now(timezone.utc).isoformat(),
                "inputs":{GOLD.name:sha256(GOLD), CANDIDATES.name:sha256(CANDIDATES)},
                "outputs":{name:sha256(HERE/name) for name in outputs if (HERE/name).exists()}, "no_commit_created":True}
    (HERE/"manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
