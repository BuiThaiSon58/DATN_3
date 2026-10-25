"""Generate RQ1a/RQ1b/RQ1c comparison figures from frozen artifacts.

The script is read-only with respect to benchmark inputs. It writes PNG/PDF
figures and a hash manifest under data/output/rq1/rq1c/figures/.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


METRICS = ("mrr", "ndcg_at_5", "hit_at_1", "hit_at_5", "recall_at_5")
METRIC_LABELS = ("MRR", "nDCG@5", "Hit@1", "Hit@5", "Recall@5")
BLUE = "#2468A2"
ORANGE = "#E07A2D"
GREEN = "#2E8B57"
TEAL = "#279E9B"
PURPLE = "#7A5195"
RED = "#C43C39"
GRAY = "#8C8C8C"
LIGHT_GRAY = "#E6E8EB"
DARK = "#243447"


def load_json(path: Path) -> dict[str, Any]:
    if not path.is_file():
        raise FileNotFoundError(path)
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError(f"Expected a JSON object: {path}")
    return value


def load_jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.is_file():
        raise FileNotFoundError(path)
    rows: list[dict[str, Any]] = []
    for line_number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        value = json.loads(line)
        if not isinstance(value, dict):
            raise ValueError(f"Expected JSON object at {path}:{line_number}")
        rows.append(value)
    return rows


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


def close(a: float, b: float, label: str) -> None:
    require(abs(a - b) <= 1e-12, f"Metric mismatch for {label}: {a} != {b}")


def style_axis(ax: Any, grid_axis: str = "y") -> None:
    ax.spines[["top", "right"]].set_visible(False)
    ax.set_axisbelow(True)
    ax.grid(axis=grid_axis, color="#E4E7EB", linewidth=0.7)


def title(fig: Any, main: str, subtitle: str) -> None:
    fig.suptitle(main, fontsize=16, fontweight="bold", y=0.985, color=DARK)
    fig.text(0.5, 0.948, subtitle, ha="center", va="top", fontsize=9.5, color="#4E5D6C")


def save(fig: Any, out_dir: Path, stem: str) -> list[Path]:
    outputs: list[Path] = []
    for extension in ("png", "pdf"):
        path = out_dir / f"{stem}.{extension}"
        fig.savefig(path, dpi=300, bbox_inches="tight", facecolor="white")
        outputs.append(path)
    plt.close(fig)
    return outputs


def bar_labels(ax: Any, bars: Any, fmt: str = ".3f", color: str = DARK) -> None:
    labels = [format(float(bar.get_height()), fmt) for bar in bars]
    ax.bar_label(bars, labels=labels, padding=3, fontsize=8.5, color=color)


def metric_row(metrics: dict[str, Any], method: str) -> list[float]:
    row = metrics[method]["candidate_conditional"]
    return [float(row[key]) for key in METRICS]


def short_document(name: str) -> str:
    mappings = {
        "FPT_Baocaotaichinh_Q1_2026_Hopnhat": "FPT Q1/26\nHN",
        "FPT_Baocaotaichinh_Q2_2025_Hopnhat": "FPT Q2/25\nHN",
        "FPT_Baocaotaichinh_Q2_2026_Congtyme": "FPT Q2/26\nCTM",
        "HPG_Baocaotaichinh_Q2_2025_Congtyme": "HPG Q2/25\nCTM",
        "HPG_Baocaotaichinh_Q2_2026_Hopnhat": "HPG Q2/26\nHN",
        "VNM_Baocaotaichinh_Q1_2025_Soatxet_Congtyme": "VNM Q1/25\nCTM",
        "VNM_Baocaotaichinh_Q2_2025_Soatxet_Hopnhat": "VNM Q2/25\nHN",
        "VNM_Baocaotaichinh_Q2_2026_Soatxet_Hopnhat": "VNM Q2/26\nHN",
    }
    return mappings.get(name, name)


def validate_sources(
    rq1a: dict[str, Any],
    rq1b: dict[str, Any],
    m5_metrics: dict[str, Any],
    evaluation: dict[str, Any],
    overlap: dict[str, Any],
    ablation: dict[str, Any],
    downstream: dict[str, Any],
    sg_summary: dict[str, Any],
    b1_rows: list[dict[str, Any]],
    b2_rows: list[dict[str, Any]],
) -> None:
    for source in (rq1a, rq1b, m5_metrics):
        counts = source["query_counts"]
        require(counts["candidate_answerable_queries"] + counts["candidate_miss_queries"] == counts["total_queries"],
                "Query count conservation failed")

    for method in ("bm25", "hard_gold", "soft_gold"):
        for metric in METRICS:
            close(
                rq1a[method]["candidate_conditional"][metric],
                rq1b[method]["candidate_conditional"][metric],
                f"RQ1a/RQ1b {method}/{metric}",
            )
            close(
                rq1a[method]["candidate_conditional"][metric],
                m5_metrics[method]["candidate_conditional"][metric],
                f"RQ1a/M5 {method}/{metric}",
            )
    for method in ("hard_extracted", "soft_extracted"):
        for metric in METRICS:
            close(
                rq1b[method]["candidate_conditional"][metric],
                m5_metrics[method]["candidate_conditional"][metric],
                f"RQ1b/M5 {method}/{metric}",
            )

    candidate = evaluation["candidate_evaluation"]
    methods = candidate["methods"]
    mismatch_count = int(candidate["original_mismatch_count"])
    table_count = int(candidate["table_candidate_count"])
    require(table_count > mismatch_count > 0, "Invalid table/mismatch counts")
    for key in ("b1_ocr_temporal_rules", "b2_table_structure_reparse", "sg_str_c7_c8_final"):
        method = methods[key]
        require(method["correctly_reconciled_original_mismatches"] + method["remaining_mismatches"] == mismatch_count,
                f"Mismatch conservation failed for {key}")
        require(method["reconcile_count"] >= method["correctly_reconciled_original_mismatches"],
                f"Invalid reconcile count for {key}")

    require(sum(int(v) for v in overlap["partition_counts"].values()) == mismatch_count,
            "Overlap partitions do not cover the mismatch set")
    require(len(b1_rows) == len(b2_rows), "B1/B2 record-count mismatch")
    require(len({row["chunk_id"] for row in b1_rows}) == len(b1_rows), "Duplicate B1 chunk_id")
    require(len({row["chunk_id"] for row in b2_rows}) == len(b2_rows), "Duplicate B2 chunk_id")

    b1_abstain = Counter(row["decision_reason"] for row in b1_rows if row["decision"] == "ABSTAIN")
    b2_abstain = Counter(row["decision_reason"] for row in b2_rows if row["decision"] == "ABSTAIN")
    require(sum(b1_abstain.values()) == methods["b1_ocr_temporal_rules"]["abstention_count"],
            "B1 abstention count mismatch")
    require(sum(b2_abstain.values()) == methods["b2_table_structure_reparse"]["abstention_count"],
            "B2 abstention count mismatch")
    require(sum(int(item["count"]) for item in sg_summary["abstain_diagnostic_breakdown"]) == sg_summary["decision_counts"]["ABSTAIN"],
            "SG-STR abstention count mismatch")

    pair = downstream["pair_impact"]
    require(pair["gold_pair_count"] + pair["non_gold_pair_count"] == pair["pair_count"],
            "Pair-impact Gold/non-Gold conservation failed")
    require(pair["gold_hard_recovered"] + pair["non_gold_hard_newly_kept"] == pair["hard_filtered_to_kept"],
            "Hard transition decomposition failed")

    require("v1_no_c7_c8" in ablation["variants"] and "c7_c8_final" in ablation["variants"],
            "Required ablation variants missing")


def plot_metric_comparison(metrics: dict[str, Any], out_dir: Path) -> list[Path]:
    panels = [
        ("Hard Filtering", ["bm25", "hard_gold", "hard_extracted", "hard_b1", "hard_b2", "hard_sgstr"]),
        ("Soft Reranking", ["bm25", "soft_gold", "soft_extracted", "soft_b1", "soft_b2", "soft_sgstr"]),
    ]
    labels = ["BM25", "RQ1a\nGold", "RQ1b\nExtracted", "RQ1c\nOCR và quy tắc\nthời gian",
              "RQ1c\nTái dựng\ncấu trúc bảng", "RQ1c\nSG-STR"]
    fig, axes = plt.subplots(1, 2, figsize=(15, 6.4), constrained_layout=False)
    title(fig, "RQ1a → RQ1b → RQ1c: hiệu quả ranking",
          "65 candidate-answerable queries; Gold là oracle; hai baseline dùng chung khâu định vị dòng nguồn")
    fig.subplots_adjust(left=0.07, right=0.985, bottom=0.20, top=0.82, wspace=0.22)
    for ax, (panel_title, methods) in zip(axes, panels):
        matrix = np.array([metric_row(metrics, method) for method in methods])
        image = ax.imshow(matrix, vmin=0.45, vmax=1.0, cmap="YlGnBu", aspect="auto")
        for row in range(matrix.shape[0]):
            for col in range(matrix.shape[1]):
                value = matrix[row, col]
                ax.text(col, row, f"{value:.3f}", ha="center", va="center",
                        fontsize=8.5, color="white" if value > 0.73 else DARK,
                        fontweight="bold" if row in (1, 5) else "normal")
        ax.set_xticks(range(len(METRIC_LABELS)), METRIC_LABELS, rotation=25, ha="right")
        ax.set_yticks(range(len(labels)), labels)
        ax.set_title(panel_title, fontsize=12, fontweight="bold", color=DARK, pad=12)
        ax.tick_params(length=0)
        for spine in ax.spines.values():
            spine.set_visible(False)
    colorbar = fig.colorbar(image, ax=axes, shrink=0.76, pad=0.018)
    colorbar.set_label("Metric score (cao hơn là tốt hơn)")
    fig.text(0.07, 0.035,
             "OBSERVED trên frozen Top-30. 22/87 candidate-miss queries không nằm trong mẫu chính này.",
             fontsize=9, color="#4E5D6C")
    return save(fig, out_dir, "01_rq1a_rq1b_rq1c_ranking_heatmap")


def plot_gold_survival(evaluation: dict[str, Any], out_dir: Path) -> list[Path]:
    hard = evaluation["ranking"]["hard_diagnostics"]
    methods = ["hard_gold", "hard_extracted", "hard_b1", "hard_b2", "hard_sgstr"]
    labels = ["RQ1a Gold", "RQ1b Extracted", "OCR và quy tắc\nthời gian",
              "Tái dựng\ncấu trúc bảng", "RQ1c SG-STR"]
    survived = [int(hard[m]["gold_survived_hard"]) for m in methods]
    total = [int(hard[m]["gold_in_frozen_pool"]) for m in methods]
    filtered = [n - s for n, s in zip(total, survived)]
    fig, ax = plt.subplots(figsize=(11, 5.8))
    title(fig, "Gold-pair survival dưới Hard Filtering",
          "Số Gold query–candidate pairs được giữ trong tổng số Gold pairs của frozen pool")
    fig.subplots_adjust(left=0.09, right=0.97, bottom=0.20, top=0.82)
    x = np.arange(len(labels))
    kept_bars = ax.bar(x, survived, color=[BLUE, ORANGE, ORANGE, TEAL, GREEN], label="Giữ lại")
    ax.bar(x, filtered, bottom=survived, color=LIGHT_GRAY, edgecolor="white", label="Bị lọc")
    for idx, bar in enumerate(kept_bars):
        ax.text(bar.get_x() + bar.get_width() / 2, survived[idx] / 2,
                f"{survived[idx]}/{total[idx]}", ha="center", va="center",
                fontsize=11, fontweight="bold", color="white" if survived[idx] > 35 else DARK)
    ax.set_xticks(x, labels)
    ax.set_ylim(0, max(total) * 1.08)
    ax.set_ylabel("Gold pairs")
    ax.legend(frameon=False, ncol=2, loc="upper center")
    style_axis(ax)
    fig.text(0.09, 0.045, "RQ1c SG-STR tăng survival từ 49 lên 59: cứu ròng 10 Gold pairs; không có Gold pair bị mất.",
             fontsize=9, color="#4E5D6C")
    return save(fig, out_dir, "02_hard_gold_pair_survival")


def plot_candidate_recovery(evaluation: dict[str, Any], out_dir: Path) -> list[Path]:
    candidate = evaluation["candidate_evaluation"]
    mismatch_count = int(candidate["original_mismatch_count"])
    method_data = candidate["methods"]
    keys = ["original_extracted", "b1_ocr_temporal_rules", "b2_table_structure_reparse", "sg_str_c7_c8_final"]
    labels = ["Original", "OCR và quy tắc\nthời gian", "Tái dựng\ncấu trúc bảng", "SG-STR"]
    corrected = [int(method_data[key]["correctly_reconciled_original_mismatches"]) for key in keys]
    remaining = [mismatch_count - value for value in corrected]
    false = [int(method_data[key]["false_corrections_on_originally_correct"]) for key in keys]
    fig, ax = plt.subplots(figsize=(10.5, 5.8))
    title(fig, "Khôi phục 92 table-row temporal mismatches",
          "Candidate-level period-set evaluation; false correction được kiểm tra riêng trên 253 candidates vốn đúng")
    fig.subplots_adjust(left=0.10, right=0.97, bottom=0.20, top=0.82)
    x = np.arange(len(labels))
    bars = ax.bar(x, corrected, color=[GRAY, ORANGE, TEAL, GREEN], label="Sửa đúng")
    ax.bar(x, remaining, bottom=corrected, color=LIGHT_GRAY, edgecolor="white", label="Còn mismatch")
    for idx, bar in enumerate(bars):
        ax.text(bar.get_x() + bar.get_width() / 2, max(corrected[idx] / 2, 3),
                str(corrected[idx]), ha="center", va="center", fontweight="bold",
                color="white" if corrected[idx] >= 10 else DARK, fontsize=11)
        ax.text(bar.get_x() + bar.get_width() / 2, mismatch_count + 3,
                f"False correction: {false[idx]}", ha="center", fontsize=8.5, color=RED if false[idx] else "#4E5D6C")
    ax.set_xticks(x, labels)
    ax.set_ylabel("Số mismatch candidates")
    ax.set_ylim(0, mismatch_count + 12)
    ax.legend(frameon=False, ncol=2, loc="upper left")
    style_axis(ax)
    fig.text(0.10, 0.045, "OBSERVED: OCR và quy tắc thời gian 1/92, Tái dựng cấu trúc bảng 19/92, SG-STR 37/92; cả ba có 0 false correction ở bản cuối.",
             fontsize=9, color="#4E5D6C")
    return save(fig, out_dir, "03_candidate_temporal_recovery")


def plot_overlap(overlap: dict[str, Any], out_dir: Path) -> list[Path]:
    counts = overlap["partition_counts"]
    order = ["B1+B2", "B2", "SG_STR", "NONE"]
    labels = ["Cả hai baseline", "Chỉ Tái dựng\ncấu trúc bảng", "Chỉ SG-STR", "Không sửa"]
    values = [int(counts[key]) for key in order]
    colors = [PURPLE, TEAL, GREEN, LIGHT_GRAY]
    total = sum(values)
    fig, ax = plt.subplots(figsize=(11.5, 4.8))
    title(fig, "Overlap các mismatch được sửa đúng",
          "Partition đầy đủ của 92 table-row temporal mismatches")
    fig.subplots_adjust(left=0.08, right=0.97, bottom=0.23, top=0.78)
    left = 0
    for value, label, color in zip(values, labels, colors):
        ax.barh(0, value, left=left, height=0.48, color=color, edgecolor="white", label=label)
        text_color = "white" if color != LIGHT_GRAY else DARK
        if value:
            if value < 5:
                ax.annotate(f"{label}: {value} ({value / total:.1%})",
                            xy=(left + value / 2, 0.20), xytext=(5.2, 0.52),
                            ha="center", va="center", fontsize=8.5, color=DARK, fontweight="bold",
                            arrowprops=dict(arrowstyle="->", lw=1.2, color=GRAY))
            else:
                ax.text(left + value / 2, 0, f"{label}\n{value} ({value / total:.1%})",
                        ha="center", va="center", fontsize=9.5, color=text_color, fontweight="bold")
        left += value
    ax.set_xlim(0, total)
    ax.set_ylim(-0.40, 0.72)
    ax.set_yticks([])
    ax.set_xlabel("Số mismatch chunks")
    ax.grid(False)
    ax.spines[["top", "right", "left"]].set_visible(False)
    fig.text(0.08, 0.055,
             "Không có overlap giữa 19 corrections của Tái dựng cấu trúc bảng và 37 corrections của SG-STR; hai phương pháp bổ sung nhau.",
             fontsize=9, color="#4E5D6C")
    return save(fig, out_dir, "04_correct_correction_overlap")


def plot_pair_impact(downstream: dict[str, Any], out_dir: Path) -> list[Path]:
    pair = downstream["pair_impact"]
    fig, ax = plt.subplots(figsize=(12, 5.6))
    title(fig, "Từ 37 corrected chunks đến 10 Gold pairs được cứu",
          "Các tầng có đơn vị và mẫu số khác nhau; đây không phải funnel theo cùng denominator")
    fig.subplots_adjust(left=0.04, right=0.97, bottom=0.17, top=0.80)
    ax.set_xlim(0, 12)
    ax.set_ylim(0, 5)
    ax.axis("off")
    boxes = [
        (1.2, 2.7, "Corrected\nchunks", pair["reconciled_chunk_count"], GREEN),
        (4.0, 2.7, "Pair\nappearances", pair["pair_count"], BLUE),
        (6.8, 2.7, "Compatibility\nthay đổi", pair["evidence_match_changed"], TEAL),
        (9.6, 2.7, "Hard\nFILTERED→KEPT", pair["hard_filtered_to_kept"], PURPLE),
    ]
    for x, y, label, value, color in boxes:
        ax.text(x, y, f"{value}\n{label}", ha="center", va="center", fontsize=11,
                fontweight="bold", color="white",
                bbox=dict(boxstyle="round,pad=0.65", facecolor=color, edgecolor="none"))
    for left, right in zip(boxes, boxes[1:]):
        ax.annotate("", xy=(right[0] - 0.75, right[1]), xytext=(left[0] + 0.75, left[1]),
                    arrowprops=dict(arrowstyle="->", lw=1.8, color=GRAY))
    ax.annotate("", xy=(10.9, 3.45), xytext=(10.25, 2.95), arrowprops=dict(arrowstyle="->", lw=1.5, color=GRAY))
    ax.annotate("", xy=(10.9, 1.95), xytext=(10.25, 2.45), arrowprops=dict(arrowstyle="->", lw=1.5, color=GRAY))
    ax.text(11.2, 3.65, f"{pair['gold_hard_recovered']} Gold pairs\nđược cứu", ha="center", va="center",
            fontsize=10.5, fontweight="bold", color=GREEN)
    ax.text(11.2, 1.75, f"{pair['non_gold_hard_newly_kept']} non-Gold pairs\nđược giữ mới", ha="center", va="center",
            fontsize=10.5, fontweight="bold", color=ORANGE)
    ax.text(4.0, 0.55,
            f"Trong {pair['pair_count']} appearances: {pair['gold_pair_count']} Gold và {pair['non_gold_pair_count']} non-Gold",
            ha="center", fontsize=9.5, color="#4E5D6C")
    return save(fig, out_dir, "05_sgstr_chunk_to_pair_impact")


def plot_safety(ablation: dict[str, Any], out_dir: Path) -> list[Path]:
    variants = ablation["variants"]
    keys = ["v1_no_c7_c8", "c7_only", "c8_only", "c7_c8_final"]
    labels = ["V1\nkhông kiểm tra", "Chỉ\nKiểm tra xung đột\nkỳ thời gian",
              "Chỉ\nKiểm tra phạm vi\ntiêu đề cha", "Hai kiểm tra\nan toàn"]
    correct = [int(variants[key]["candidate"]["corrected_mismatches"]) for key in keys]
    false = [int(variants[key]["candidate"]["false_corrections"]) for key in keys]
    hard_mrr = [float(variants[key]["ranking"]["hard_candidate_conditional"]["mrr"]) for key in keys]
    soft_mrr = [float(variants[key]["ranking"]["soft_candidate_conditional"]["mrr"]) for key in keys]
    fig, axes = plt.subplots(1, 2, figsize=(13, 5.7))
    title(fig, "Hai kiểm tra an toàn: safety thay đổi nhưng MRR không đổi",
          "Post-hoc ablation trên cùng frozen benchmark; không phải independent validation")
    fig.subplots_adjust(left=0.075, right=0.98, bottom=0.24, top=0.80, wspace=0.27)
    x = np.arange(len(labels))
    ax = axes[0]
    width = 0.36
    bars1 = ax.bar(x - width / 2, correct, width, color=GREEN, label="Sửa đúng mismatch")
    bars2 = ax.bar(x + width / 2, false, width, color=RED, label="False correction")
    ax.bar_label(bars1, padding=3, fontsize=9)
    ax.bar_label(bars2, padding=3, fontsize=9)
    ax.set_xticks(x, labels)
    ax.tick_params(axis="x", labelsize=8)
    ax.set_ylabel("Candidates")
    ax.set_title("Candidate-level safety", fontweight="bold", color=DARK)
    ax.legend(frameon=False, fontsize=8.5)
    style_axis(ax)

    ax = axes[1]
    ax.plot(x, hard_mrr, marker="o", linewidth=2.2, color=PURPLE, label="Hard MRR")
    ax.plot(x, soft_mrr, marker="o", linewidth=2.2, color=ORANGE, label="Soft MRR")
    for i, value in enumerate(hard_mrr):
        ax.text(i, value + 0.0025, f"{value:.3f}", ha="center", fontsize=8.5)
    for i, value in enumerate(soft_mrr):
        ax.text(i, value - 0.0055, f"{value:.3f}", ha="center", fontsize=8.5)
    ax.set_xticks(x, labels)
    ax.tick_params(axis="x", labelsize=8)
    ax.set_ylim(min(hard_mrr) - 0.02, max(soft_mrr) + 0.02)
    ax.set_ylabel("MRR")
    ax.set_title("Ranking metric", fontweight="bold", color=DARK)
    ax.legend(frameon=False, fontsize=8.5)
    style_axis(ax)
    fig.text(0.075, 0.045,
             "V1 có 4 false corrections; các gate loại chúng nhưng ranking metrics báo cáo vẫn giữ nguyên.",
             fontsize=9, color="#4E5D6C")
    return save(fig, out_dir, "06_c7_c8_safety_vs_mrr")


def compact_reason(reason: str) -> str:
    replacements = {
        "DATE_WITHOUT_POINT_OR_DURATION_CUE": "Ngày thiếu point/duration cue",
        "AMBIGUOUS_TEMPORAL_HEADER_ASSIGNMENT": "Gán temporal header mơ hồ",
        "NO_UNIQUE_ROW_MATCH": "Không có unique row match",
        "NO_TEMPORAL_EXPRESSION": "Không có temporal expression",
        "E1_TABLE_REGION_INVALID": "Table region không hợp lệ",
        "EMPTY_TEMPORAL_TEXT": "Temporal text rỗng",
        "AMBIGUOUS_HEADER_PATH": "Header path mơ hồ",
        "AMBIGUOUS_COLUMN_CLUSTERING": "Column clustering mơ hồ",
        "INSUFFICIENT_MULTI_ROW_COLUMN_EVIDENCE": "Thiếu multi-row evidence",
        "NO_DURATION_PARENT_FOR_POINT_ENDPOINTS": "POINT endpoints thiếu duration parent",
        "NO_DURATION_PARENT_FOR_YEAR_HEADERS": "YEAR headers thiếu duration parent",
        "YTD_PARENT_WITHOUT_QUARTER": "YTD parent thiếu quarter",
        "INCOMPLETE_PARENT_GROUP_COVERAGE": "Parent-group coverage thiếu",
    }
    return replacements.get(reason, reason.replace("_", " ").title())


def plot_abstentions(
    evaluation: dict[str, Any],
    sg_summary: dict[str, Any],
    b1_rows: list[dict[str, Any]],
    b2_rows: list[dict[str, Any]],
    out_dir: Path,
) -> list[Path]:
    method_data = evaluation["candidate_evaluation"]["methods"]
    counters = [
        Counter(row["decision_reason"] for row in b1_rows if row["decision"] == "ABSTAIN"),
        Counter(row["decision_reason"] for row in b2_rows if row["decision"] == "ABSTAIN"),
        Counter({item["reason"]: int(item["count"]) for item in sg_summary["abstain_diagnostic_breakdown"]}),
    ]
    names = ["OCR và quy tắc thời gian", "Tái dựng cấu trúc bảng", "SG-STR"]
    colors = [ORANGE, TEAL, GREEN]
    totals = [
        int(method_data["b1_ocr_temporal_rules"]["abstention_count"]),
        int(method_data["b2_table_structure_reparse"]["abstention_count"]),
        int(method_data["sg_str_c7_c8_final"]["abstention_count"]),
    ]
    fig, axes = plt.subplots(1, 3, figsize=(18, 6.5))
    title(fig, "Failure modes dẫn đến ABSTAIN",
          "Hai baseline dùng decision reasons; SG-STR dùng diagnostic breakdown — không coi các nhãn là taxonomy đồng nhất")
    fig.subplots_adjust(left=0.15, right=0.985, bottom=0.12, top=0.81, wspace=0.65)
    for ax, counter, name, color, total in zip(axes, counters, names, colors, totals):
        items = sorted(counter.items(), key=lambda item: (item[1], item[0]))
        labels = [compact_reason(key) for key, _ in items]
        values = [value for _, value in items]
        bars = ax.barh(range(len(items)), values, color=color)
        ax.set_yticks(range(len(items)), labels, fontsize=8.5)
        ax.bar_label(bars, padding=3, fontsize=8.5)
        ax.set_title(f"{name}: {total} ABSTAIN", fontweight="bold", color=DARK)
        ax.set_xlabel("Candidates")
        ax.margins(x=0.18)
        style_axis(ax, grid_axis="x")
    return save(fig, out_dir, "07_abstain_failure_modes")


def plot_document_recovery(evaluation: dict[str, Any], out_dir: Path) -> list[Path]:
    methods = evaluation["candidate_evaluation"]["methods"]
    original_docs = methods["original_extracted"]["per_document"]
    documents = list(original_docs)
    mismatch = [int(original_docs[doc]["original_mismatches"]) for doc in documents]
    series = [
        ("OCR và quy tắc thời gian", "b1_ocr_temporal_rules", ORANGE),
        ("Tái dựng cấu trúc bảng", "b2_table_structure_reparse", TEAL),
        ("SG-STR", "sg_str_c7_c8_final", GREEN),
    ]
    fig, ax = plt.subplots(figsize=(15, 6.4))
    title(fig, "Mismatch và correct corrections theo tài liệu",
          "Phân bố theo document cho thấy Tái dựng cấu trúc bảng và SG-STR sửa các nhóm nguồn khác nhau")
    fig.subplots_adjust(left=0.075, right=0.985, bottom=0.26, top=0.80)
    x = np.arange(len(documents))
    ax.bar(x, mismatch, width=0.78, color=LIGHT_GRAY, edgecolor=GRAY, label="Original mismatches")
    width = 0.20
    offsets = (-width, 0.0, width)
    for (label, key, color), offset in zip(series, offsets):
        values = [int(methods[key]["per_document"][doc]["correct_corrections"]) for doc in documents]
        bars = ax.bar(x + offset, values, width=width * 0.92, color=color, label=f"{label} sửa đúng")
        ax.bar_label(bars, labels=[str(v) if v else "" for v in values], padding=2, fontsize=8)
    ax.set_xticks(x, [short_document(doc) for doc in documents])
    ax.set_ylabel("Candidates")
    ax.legend(frameon=False, ncol=4, loc="upper center", bbox_to_anchor=(0.5, 1.10))
    style_axis(ax)
    fig.text(0.075, 0.045,
             "OBSERVED: Tái dựng cấu trúc bảng tập trung ở HPG Q2/26 và VNM Q1/25; SG-STR ở FPT Q1/26, FPT Q2/26 và VNM Q2/25.",
             fontsize=9, color="#4E5D6C")
    return save(fig, out_dir, "08_document_level_recovery")


def plot_dashboard(metrics: dict[str, Any], evaluation: dict[str, Any], overlap: dict[str, Any], out_dir: Path) -> list[Path]:
    fig, axes = plt.subplots(2, 2, figsize=(15, 10.5))
    title(fig, "RQ1a–RQ1c: provenance đúng, provenance trích xuất và selective reconciliation",
          "Tổng quan trên 65 candidate-answerable queries và 92 table-row temporal mismatches")
    fig.subplots_adjust(left=0.075, right=0.98, bottom=0.09, top=0.88, hspace=0.39, wspace=0.25)

    labels = ["BM25", "Gold", "Extracted", "OCR và quy tắc\nthời gian", "Tái dựng\ncấu trúc bảng", "SG-STR"]
    hard_methods = ["bm25", "hard_gold", "hard_extracted", "hard_b1", "hard_b2", "hard_sgstr"]
    soft_methods = ["bm25", "soft_gold", "soft_extracted", "soft_b1", "soft_b2", "soft_sgstr"]
    colors = [GRAY, BLUE, ORANGE, "#E8A46A", TEAL, GREEN]
    x = np.arange(len(labels))

    ax = axes[0, 0]
    hard_values = [metrics[m]["candidate_conditional"]["mrr"] for m in hard_methods]
    bars = ax.bar(x, hard_values, color=colors)
    bar_labels(ax, bars)
    ax.set_xticks(x, labels, rotation=20, ha="right")
    ax.set_ylim(0.50, 0.96)
    ax.set_title("Hard MRR", fontweight="bold", color=DARK)
    style_axis(ax)

    ax = axes[0, 1]
    soft_values = [metrics[m]["candidate_conditional"]["mrr"] for m in soft_methods]
    bars = ax.bar(x, soft_values, color=colors)
    bar_labels(ax, bars)
    ax.set_xticks(x, labels, rotation=20, ha="right")
    ax.set_ylim(0.50, 0.80)
    ax.set_title("Soft MRR", fontweight="bold", color=DARK)
    style_axis(ax)

    candidate = evaluation["candidate_evaluation"]
    method_data = candidate["methods"]
    ax = axes[1, 0]
    recovery_keys = ["b1_ocr_temporal_rules", "b2_table_structure_reparse", "sg_str_c7_c8_final"]
    recovery_labels = ["OCR và quy tắc\nthời gian", "Tái dựng\ncấu trúc bảng", "SG-STR"]
    recovered = [method_data[key]["correctly_reconciled_original_mismatches"] for key in recovery_keys]
    bars = ax.bar(recovery_labels, recovered, color=[ORANGE, TEAL, GREEN])
    ax.bar_label(bars, labels=[f"{v}/92" for v in recovered], padding=3, fontsize=10)
    ax.set_ylim(0, 43)
    ax.set_ylabel("Correctly reconciled candidates")
    ax.set_title("Candidate recovery", fontweight="bold", color=DARK)
    style_axis(ax)

    ax = axes[1, 1]
    partition = overlap["partition_counts"]
    order = ["B1+B2", "B2", "SG_STR", "NONE"]
    partition_labels = ["Cả hai\nbaseline", "Chỉ Tái dựng\ncấu trúc bảng", "Chỉ SG-STR", "Không sửa"]
    values = [partition[key] for key in order]
    bars = ax.bar(partition_labels, values, color=[PURPLE, TEAL, GREEN, LIGHT_GRAY])
    ax.bar_label(bars, padding=3, fontsize=10)
    ax.set_ylim(0, max(values) + 8)
    ax.set_title("Overlap trên 92 mismatches", fontweight="bold", color=DARK)
    style_axis(ax)

    fig.text(0.075, 0.025,
             "Gold = oracle RQ1a; Extracted = RQ1b; hai baseline và SG-STR = RQ1c. Kết quả là in-sample trên frozen benchmark.",
             fontsize=9, color="#4E5D6C")
    return save(fig, out_dir, "00_rq1_research_story_dashboard")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo-root", type=Path, default=Path(__file__).resolve().parents[4])
    parser.add_argument("--output-dir", type=Path)
    args = parser.parse_args()
    root = args.repo_root.resolve()
    out_dir = (args.output_dir or root / "data/output/rq1/rq1c/figures").resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    paths = {
        "rq1a_ranking": root / "data/output/rq1/rq1a/v2/evaluation/ranking_metrics.json",
        "rq1b_ranking": root / "data/output/rq1/rq1b/v2/evaluation/ranking_metrics.json",
        "m5_ranking": root / "data/output/rq1/rq1c/milestone5/ranking_evaluation/ranking_metrics.json",
        "m5_evaluation": root / "data/output/rq1/rq1c/milestone5/evaluation_summary.json",
        "overlap": root / "data/output/rq1/rq1c/milestone5/overlap_analysis.json",
        "ablation": root / "data/output/rq1/rq1c/ablation_summary.json",
        "downstream": root / "data/output/rq1/rq1c/downstream_summary.json",
        "sg_summary": root / "data/gold/rq1/rq1c_audit/experiment/rq1c_final_summary.json",
        "b1_inference": root / "data/output/rq1/rq1c/baselines/b1_full_inference.jsonl",
        "b2_inference": root / "data/output/rq1/rq1c/baselines/b2_full_inference.jsonl",
    }
    rq1a = load_json(paths["rq1a_ranking"])
    rq1b = load_json(paths["rq1b_ranking"])
    m5_metrics = load_json(paths["m5_ranking"])
    evaluation = load_json(paths["m5_evaluation"])
    overlap = load_json(paths["overlap"])
    ablation = load_json(paths["ablation"])
    downstream = load_json(paths["downstream"])
    sg_summary = load_json(paths["sg_summary"])
    b1_rows = load_jsonl(paths["b1_inference"])
    b2_rows = load_jsonl(paths["b2_inference"])

    validate_sources(rq1a, rq1b, m5_metrics, evaluation, overlap, ablation, downstream, sg_summary, b1_rows, b2_rows)

    plt.rcParams.update({
        "font.family": "DejaVu Sans",
        "font.size": 10,
        "axes.labelcolor": DARK,
        "xtick.color": DARK,
        "ytick.color": DARK,
    })

    outputs: list[Path] = []
    outputs += plot_dashboard(m5_metrics, evaluation, overlap, out_dir)
    outputs += plot_metric_comparison(m5_metrics, out_dir)
    outputs += plot_gold_survival(evaluation, out_dir)
    outputs += plot_candidate_recovery(evaluation, out_dir)
    outputs += plot_overlap(overlap, out_dir)
    outputs += plot_pair_impact(downstream, out_dir)
    outputs += plot_safety(ablation, out_dir)
    outputs += plot_abstentions(evaluation, sg_summary, b1_rows, b2_rows, out_dir)
    outputs += plot_document_recovery(evaluation, out_dir)

    manifest = {
        "classification": "RQ1C_FIGURES_FROM_EXISTING_FROZEN_METRICS",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "script": str(Path(__file__).resolve().relative_to(root)).replace("\\", "/"),
        "input_sha256": {
            str(path.relative_to(root)).replace("\\", "/"): sha256(path)
            for path in paths.values()
        },
        "validation": "PASS",
        "scope": {
            "ranking_view": "candidate_conditional",
            "candidate_answerable_queries": m5_metrics["query_counts"]["candidate_answerable_queries"],
            "candidate_miss_queries": m5_metrics["query_counts"]["candidate_miss_queries"],
            "table_candidates": evaluation["candidate_evaluation"]["table_candidate_count"],
            "table_temporal_mismatches": evaluation["candidate_evaluation"]["original_mismatch_count"],
            "b1_b2_comparison": evaluation["conditional_comparison"],
            "independent_holdout": "MISSING",
        },
        "figures": [
            {
                "path": str(path.relative_to(root)).replace("\\", "/"),
                "sha256": sha256(path),
            }
            for path in outputs
        ],
    }
    manifest_path = out_dir / "figure_manifest.json"
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Validation: PASS")
    print(f"Generated {len(outputs)} figure files in {out_dir}")
    print(f"Manifest: {manifest_path}")


if __name__ == "__main__":
    main()
