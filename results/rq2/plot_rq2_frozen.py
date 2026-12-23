import csv
import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter

root = Path(sys.argv[1])
metrics = json.loads((root / "RQ2_METRICS.json").read_text(encoding="utf-8"))
manifest = json.loads((root / "manifest.json").read_text(encoding="utf-8"))
assert manifest["gold_top100_pool_matches"] == manifest["query_count"]
assert all(metrics["official_ready"].values())
out = root / "figures"
out.mkdir(exist_ok=True)
methods = {
    "bm25": ("BM25", "#526678", ":"),
    "hard_off": ("Hard · OFF", "#A44112", "--"),
    "hard_on": ("Hard · ON", "#A44112", "-"),
    "soft_off": ("Soft · OFF", "#195CA3", "--"),
    "soft_on": ("Soft · ON", "#195CA3", "-"),
}
modes = {
    "representation": ("Bằng chứng trong biểu diễn cố định", "macro_coverage_at_k", "sufficiency_rate_at_k"),
    "usable_confirmed": ("Bằng chứng có thể sử dụng đã xác nhận", "macro_usable_coverage_at_k", "usable_sufficiency_rate_at_k"),
}
ks = [1, 5, 10, 20, 30]
rows = []
for mode, (_, coverage, sufficiency) in modes.items():
    for method in methods:
        result = metrics[mode][method]
        assert result["validation_report"]["status"] == "PASS"
        for item in result["aggregate_metrics"]:
            rows.append(dict(mode=mode, method=method, k=item["k"], population=item["population"],
                             query_count=item["query_count"], coverage=item[coverage], sufficiency=item[sufficiency]))
with (root / "RQ2_SUMMARY.csv").open("w", encoding="utf-8-sig", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=list(rows[0]))
    writer.writeheader()
    writer.writerows(rows)

plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False})
titles = {"coverage": "Coverage trung bình", "sufficiency": "Tỷ lệ câu đủ bằng chứng"}
all_rows = {(r["mode"], r["method"], r["k"]): r for r in rows if r["population"] == "ALL_ELIGIBLE"}
assert len(all_rows) == 50 and {r["query_count"] for r in all_rows.values()} == {81}

def save(fig, name):
    for suffix in ("png", "pdf"):
        fig.savefig(out / f"{name}.{suffix}", dpi=220, bbox_inches="tight", facecolor="white")
    plt.close(fig)

for mode, (title, _, _) in modes.items():
    fig, axes = plt.subplots(1, 2, figsize=(10.3, 4.2), sharey=True)
    for ax, field in zip(axes, titles):
        for method, (label, color, line) in methods.items():
            values = [all_rows[mode, method, k][field] for k in ks]
            ax.plot(ks, values, color=color, linestyle=line, marker="o" if method.endswith("_on") else "s",
                    markerfacecolor=color if method.endswith("_on") else "white", linewidth=1.7, label=label)
        ax.set(title=titles[field], xlabel="Số kết quả đầu (k)", xticks=ks, ylim=(0, 1))
        ax.yaxis.set_major_formatter(PercentFormatter(1))
        ax.grid(axis="y", alpha=.23)
    handles, labels = axes[0].get_legend_handles_labels()
    fig.suptitle(f"RQ2 · {title}", fontsize=15, fontweight="bold")
    fig.legend(handles, labels, loc="lower center", ncol=5, frameon=False)
    fig.subplots_adjust(top=.81, bottom=.23, wspace=.15)
    save(fig, f"rq2-{mode.replace('_', '-')}")

fig, axes = plt.subplots(1, 2, figsize=(10.3, 4.2), sharey=True)
for ax, field, paired_key in zip(axes, titles, ("usable_coverage_at_k", "usable_sufficiency_at_k")):
    for ranker, color in (("hard", "#A44112"), ("soft", "#195CA3")):
        values = [100 * metrics["paired_usable_confirmed"][ranker][str(k)][paired_key]["delta_on_minus_off"] for k in ks]
        ax.plot(ks, values, color=color, marker="o", label=ranker.title())
    ax.axhline(0, color="#526678", linestyle=":", linewidth=1)
    ax.set(title=titles[field], xlabel="Số kết quả đầu (k)", xticks=ks)
    ax.grid(axis="y", alpha=.23)
axes[0].set_ylabel("Chênh lệch (điểm phần trăm)")
handles, labels = axes[0].get_legend_handles_labels()
fig.suptitle("RQ2 · Thay đổi khi bật SG-STR", fontsize=15, fontweight="bold")
fig.legend(handles, labels, loc="lower center", ncol=2, frameon=False)
fig.subplots_adjust(top=.81, bottom=.23, wspace=.15)
save(fig, "rq2-sgstr-delta")

for mode in modes:
    for method in methods:
        print(all_rows[mode, method, 5])
print("Temporal:", metrics["temporal_claim_transitions"])
gate_fields = ("query_requirements_final", "exclusions_final", "source_eligibility_final", "usable_evaluation_ready")
gold = json.loads(Path("data/gold/rq2/manifest.json").read_text(encoding="utf-8"))
missing = [f for f in gate_fields if gold.get(f) is not True]
summary = [
    "# RQ2 trên Gold đã khóa",
    "",
    f"Đã chấm 81 câu đủ điều kiện và loại 6 câu theo manifest. Toàn bộ {manifest['query_count']} pool BM25 Top 100 khớp tập đã khóa.",
    "BM25 dùng làm baseline. Hard và Soft dùng chung pool, mỗi phương pháp có hai nhánh SG-STR OFF và ON.",
    "",
    "Coverage là tỷ lệ đơn vị bằng chứng được đáp ứng, lấy trung bình theo câu. Sufficiency là tỷ lệ câu đáp ứng tất cả đơn vị bắt buộc.",
    "CSV lưu cả toàn bộ 81 câu và nhóm câu có đủ bằng chứng trong pool. Hình dùng toàn bộ 81 câu.",
    "Chế độ representation dùng nhóm bằng chứng trong biểu diễn cố định. Chế độ usable_confirmed tính cả ánh xạ kỳ nguồn đủ điều kiện, khi ánh xạ hiệu lực và đoạn xuất hiện trong kết quả.",
    "",
    "## Top 5 trên usable_confirmed",
    "",
    "| Cấu hình | Coverage | Sufficiency | Số câu đủ |",
    "|---|---:|---:|---:|",
]
for method, (label, _, _) in methods.items():
    row = all_rows["usable_confirmed", method, 5]
    summary.append(f"| {label} | {row['coverage']:.2%} | {row['sufficiency']:.2%} | {round(81 * row['sufficiency'])}/81 |")
summary += [
    "",
    "## Tệp tái lập",
    "",
    "- RQ2_METRICS.json chứa kết quả đầy đủ theo câu, các so sánh ghép cặp và chuyển trạng thái ánh xạ kỳ.",
    "- RQ2_SUMMARY.csv chứa kết quả gộp. Các hình PNG và PDF nằm trong figures/.",
    "- manifest.json chứa checksum của thứ hạng và Gold đã dùng.",
    f"- Thư mục suy luận SG-STR được dùng là {manifest['sgstr_inference']}.",
    "",
    "Tất cả kiểm tra dữ liệu đầu vào của lượt chấm đều đạt. Runner lưu trạng thái DIAGNOSTIC.",
]
if missing:
    summary.append("Gate chấm chính thức riêng yêu cầu các cờ manifest sau được xác nhận: " + ", ".join(missing) + ".")
(root / "RQ2_REPORT.md").write_text("\n".join(summary) + "\n", encoding="utf-8")