"""Build thesis figures from a scored Development or Adaptation batch."""

import argparse
from collections import Counter, defaultdict
import csv
import json
from pathlib import Path
import re
import sys
import unicodedata

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from run_manual import BENCH, ROOT, digest, read, verify
from run_research_comparison import DATA, REVISION


LABELS = {
    "extracted": "Extracted", "rule_based": "Rule-Based", "semantic_v3": "Semantic V3",
    "pre_hsv": "SG-STR Pre-HSV", "sgstr_v1_0": "SG-STR v1.0", "sgstr_v1_1": "SG-STR v1.1",
}
COLORS = dict(zip(LABELS, ("#667085", "#946b28", "#4d78a8", "#8665a5", "#3b8370", "#183d66")))
PAIRS = (("Publication gate", "semantic_v3", "pre_hsv"),
         ("C8 contract", "pre_hsv", "sgstr_v1_1"),
         ("BEGIN_PERIOD revision", "sgstr_v1_0", "sgstr_v1_1"))
METRICS = ("PS-EM", "VPM-EM")


def jsonl(path):
    with path.open(encoding="utf-8-sig") as stream:
        return [json.loads(line) for line in stream if line.strip()]


def normalized(text):
    text = unicodedata.normalize("NFD", str(text).lower().replace("đ", "d"))
    return "".join(c for c in text if not unicodedata.combining(c))


def category(chunk):
    headers = []
    for value in chunk["context"].get("values", []):
        for key in ("raw_temporal_header", "parent_header", "period_label"):
            header = value.get(key)
            if isinstance(header, dict):
                header = header.get("raw_text")
            if header:
                headers.append(header)
    text = " | ".join(map(normalized, headers))
    if re.search(r"\b(dau ky|dau nam|opening balance|beginning(?: of)? (?:the )?(?:period|year)|begin_period|begin_year)\b", text):
        return "Opening header"
    if re.search(r"\b(cuoi ky|cuoi nam|closing balance|end(?: of)? (?:the )?(?:period|year)|end_period)\b", text):
        return "Closing header"
    if re.search(r"\b\d{1,4}[-/.]\d{1,2}[-/.]\d{1,4}\b", text):
        return "Explicit date header"
    return "Other or missing header"


def source_rows(batch, dataset, method):
    paths = ([batch / "all" / method / "evaluation/candidate_outcomes.csv"] if dataset == "development"
             else [batch / split / method / "gold_evaluation_records.jsonl" for split in ("dev", "test")])
    result = {}
    for path in paths:
        if dataset == "development":
            with path.open(encoding="utf-8-sig", newline="") as stream:
                records = list(csv.DictReader(stream))
            flags = ("original_set_correct", "final_set_correct", "original_mapping_correct", "final_mapping_correct")
        else:
            records = jsonl(path)
            flags = ("original_chunk_exact", "final_chunk_exact", "original_value_exact", "final_value_exact")
        for row in records:
            key = row["chunk_id"]
            if key in result:
                raise ValueError(f"Duplicate score for {key}")
            values = [row[flag] in (True, "True") for flag in flags]
            result[key] = (values, row["decision"] in {"KEEP_VERIFIED", "RECONCILE"})
    return result


def ratio(n, d):
    return 100 * n / d if d else float("nan")


def metrics(rows, chunks, keys, extracted=False):
    for offset in (0, 2):
        initial = final = repaired = harmed = issued = correct_issued = 0
        pdfs = defaultdict(list)
        for key in sorted(keys):
            values, publication = rows[key]
            before, after = values[offset:offset + 2]
            if extracted:
                after, publication = before, False
            initial += before
            final += after
            repaired += not before and after
            harmed += before and not after
            issued += publication
            correct_issued += publication and after
            pdfs[chunks[key]["source_file"]].append(after)
        yield {
            "n": len(keys), "pdfs": len(pdfs), "exact": final, "micro_pct": ratio(final, len(keys)),
            "macro_pdf_pct": float(np.mean([ratio(sum(flags), len(flags)) for flags in pdfs.values()])) if pdfs else float("nan"),
            "initial_mismatch": len(keys) - initial, "initial_correct": initial,
            "corrected": repaired, "corrected_pct": ratio(repaired, len(keys) - initial),
            "false_corrections": harmed, "false_pct": ratio(harmed, initial),
            "net_error_reduction": repaired - harmed, "issued": issued,
            "correct_issued": correct_issued, "wrong_issued": issued - correct_issued,
            "precision_pct": ratio(correct_issued, issued),
            "coverage_pct": None if extracted else ratio(issued, len(keys)),
        }


def save(fig, figures, name):
    for extension in ("pdf", "png"):
        fig.savefig(figures / f"{name}.{extension}", dpi=300, bbox_inches="tight")
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("batch", type=Path)
    args = parser.parse_args()
    batch = args.batch.resolve()
    manifest = read(batch / "run_manifest.json")
    dataset = manifest["dataset"]
    if dataset not in {"development", "adaptation"}:
        parser.error("Only Development and Adaptation are supported")
    for path, checksum in manifest["outputs_sha256"].items():
        verify(batch / path, checksum)
    gold_path = ROOT / manifest["gold_path"]
    verify(gold_path, manifest["gold_sha256"])
    gold = jsonl(gold_path)
    data = DATA / dataset
    verify(data / "chunks/chunks_clean.jsonl", manifest["chunks_sha256"])
    chunks = {r["chunk_id"]: r for r in jsonl(data / "chunks/chunks_clean.jsonl")}
    if dataset == "development":
        registry = jsonl(data / "source/benchmark_records.jsonl")
        record_keys = {r["record_id"]: r["chunk_id"] for r in registry}
        split_keys = {part: {r["chunk_id"] for r in registry if r["dataset_split"] == part}
                      for part in ("dev", "test")}
    else:
        record_keys = {r["chunk_id"]: r["chunk_id"] for r in gold}
        split_keys = {part: {r["chunk_id"] for r in jsonl(data / f"splits/{part}/value_period_gold.jsonl")}
                      for part in ("dev", "test")}
    gold_by_key = {record_keys[r.get("record_id") if dataset == "development" else r["chunk_id"]]: r for r in gold}
    eligible = {key for key, row in gold_by_key.items() if row["annotation_status"] == "HUMAN_APPROVED"}
    groups = {key: category(chunks[key]) for key in eligible}
    rows = {method: source_rows(batch, dataset, method) for method in list(LABELS)[1:]}
    rows["extracted"] = rows["sgstr_v1_1"]
    assert all(set(values) == eligible for values in rows.values())
    assert all(len({(v[key][0][0], v[key][0][2]) for v in rows.values()}) == 1 for key in eligible)

    cohorts = {"all": eligible, **{part: keys & eligible for part, keys in split_keys.items()}}
    cohorts.update({group: {key for key in eligible if groups[key] == group}
                    for group in sorted(set(groups.values()))})
    table = []
    for cohort, keys in cohorts.items():
        for method in LABELS:
            if not keys:
                continue
            for metric, summary in zip(METRICS, metrics(rows[method], chunks, keys, method == "extracted")):
                table.append({"cohort": cohort, "method": method, "metric": metric, **summary})
    figures = batch / "figures"
    figures.mkdir(exist_ok=True)
    with (batch / "metrics.csv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(table[0]))
        writer.writeheader()
        writer.writerows(table)
    plt.rcParams.update({"font.family": "DejaVu Sans", "axes.spines.top": False,
                         "axes.spines.right": False, "axes.titleweight": "bold"})
    title = dataset.capitalize()
    all_metrics = {(r["method"], r["metric"]): r for r in table if r["cohort"] == "all"}

    fig, ax = plt.subplots(figsize=(7, 4))
    bottom = np.zeros(len(split_keys), dtype=int)
    for status, color in (("HUMAN_APPROVED", "#386e93"), ("EXCLUDED", "#b8874d")):
        counts = [sum(gold_by_key[k]["annotation_status"] == status for k in keys) for keys in split_keys.values()]
        bars = ax.bar(list(split_keys), counts, bottom=bottom, label=status, color=color, width=0.55)
        if status == "HUMAN_APPROVED":
            ax.bar_label(bars, labels=[f"{count:,}" if count else "" for count in counts],
                         label_type="center", color="white", fontweight="bold")
        else:
            ax.bar_label(bars, labels=[f"{count:,} excluded" if count else "" for count in counts],
                         padding=5, color="#694819")
        bottom += counts
    ax.set(title=f"{title} · Evaluation record distribution", ylabel="Table rows", ylim=(0, max(bottom) * 1.13))
    ax.legend(frameon=False)
    save(fig, figures, "fig01_dataset_distribution")

    types = Counter(m["canonical_period"]["type"] for key in eligible
                    for m in gold_by_key[key]["gold_value_period_mappings"])
    fig, ax = plt.subplots(figsize=(7, 3.5))
    bars = ax.barh(list(types), list(types.values()), color="#386e93")
    ax.bar_label(bars, padding=4)
    ax.set(title=f"{title} · Gold temporal type distribution", xlabel="Approved value mappings",
           xlim=(0, max(types.values()) * 1.15))
    save(fig, figures, "fig02_temporal_distribution")

    audit = None
    if dataset == "adaptation":
        audit_path = REVISION / "manifest.json"
        audit = read(audit_path)
        extra = audit["additional_changed_mappings"]
        previous = audit["cumulative_changed_mappings"] - extra
        fig, ax = plt.subplots(figsize=(7, 3.5))
        bars = ax.barh([f"Revision {previous}", "Additional corrections"], [previous, extra],
                       color=["#386e93", "#3b8370"])
        ax.bar_label(bars, padding=4)
        ax.set(title="Adaptation · Confirmed Gold corrections", xlabel="Value mappings",
               xlim=(0, max(previous, extra) * 1.15))
        save(fig, figures, "fig03_gold_audit")

    fig, ax = plt.subplots(figsize=(9, 4.6))
    x = np.arange(len(LABELS))
    for i, metric in enumerate(METRICS):
        bars = ax.bar(x + (i - 0.5) * 0.36,
                      [all_metrics[method, metric]["micro_pct"] for method in LABELS], 0.36,
                      label=metric, color=list(COLORS.values()), alpha=1 if i == 0 else 0.55,
                      hatch="" if i == 0 else "//")
        ax.bar_label(bars, fmt="%.1f", padding=2, fontsize=8)
    ax.set(xticks=x, xticklabels=list(LABELS.values()), ylim=(0, 100), ylabel="Micro exact match (%)",
           title=f"{title} · Overall temporal resolution")
    plt.setp(ax.get_xticklabels(), rotation=17, ha="right")
    ax.legend(frameon=False, loc="lower right")
    save(fig, figures, "fig04_baseline_comparison")

    methods = list(LABELS)[1:]
    fig, axes = plt.subplots(1, 2, figsize=(10, 4), sharey=True, layout="constrained")
    for ax, (field, caption) in zip(axes, (("corrected_pct", "Corrected / initially wrong"),
                                          ("false_pct", "False corrections / initially correct"))):
        bars = ax.barh([LABELS[m] for m in methods], [all_metrics[m, "PS-EM"][field] for m in methods],
                       color=[COLORS[m] for m in methods])
        ax.bar_label(bars, fmt="%.2f", padding=2, fontsize=8)
        ax.set(xlabel=f"{caption} (%)", xlim=(0, max(1, max(bar.get_width() for bar in bars)) * 1.22))
    axes[0].invert_yaxis()
    fig.suptitle(f"{title} · Correction effectiveness and safety (PS-EM)")
    save(fig, figures, "fig05_correction_safety")

    fig, ax = plt.subplots(figsize=(7, 4))
    for m in methods:
        row = all_metrics[m, "PS-EM"]
        if row["issued"]:
            ax.scatter(row["coverage_pct"], row["precision_pct"], color=COLORS[m], s=75, label=LABELS[m])
    ax.set(title=f"{title} · Issuance precision and coverage (PS-EM)", xlabel="Issued / eligible rows (%)",
           ylabel="Correct / issued rows (%)", xlim=(0, 103), ylim=(0, 103))
    ax.legend(frameon=False, loc="lower right")
    save(fig, figures, "fig06_precision_coverage")

    fig, ax = plt.subplots(figsize=(8, 4))
    opening = {r["method"]: r["micro_pct"] for r in table if r["cohort"] == "Opening header" and r["metric"] == "PS-EM"}
    labels = [name for name, _, _ in PAIRS]
    deltas = [all_metrics[b, "PS-EM"]["micro_pct"] - all_metrics[a, "PS-EM"]["micro_pct"] for _, a, b in PAIRS]
    if opening:
        labels.append(f"Revision · opening headers (n={len(cohorts['Opening header'])})")
        deltas.append(opening["sgstr_v1_1"] - opening["sgstr_v1_0"])
    bars = ax.barh(labels, deltas, color=["#386e93" if delta >= 0 else "#a65352" for delta in deltas])
    ax.bar_label(bars, labels=[f"{d:+.2f}" for d in deltas], padding=4)
    margin = max(0.5, max(map(abs, deltas)) * 0.2)
    ax.set(xlim=(min(0, *deltas) - margin, max(0, *deltas) + margin),
           title=f"{title} · Paired configuration differences", xlabel="PS-EM change (percentage points)")
    ax.axvline(0, color="#333333", linewidth=0.8)
    ax.invert_yaxis()
    save(fig, figures, "fig07_ablation")

    heat = {(r["cohort"], r["method"]): r["micro_pct"] for r in table if r["metric"] == "PS-EM"}
    categories = sorted(set(groups.values()))
    values = np.array([[heat[cohort, method] for method in LABELS] for cohort in categories])
    fig, ax = plt.subplots(figsize=(9, 4))
    cells = ax.imshow(values, cmap="Blues", vmin=0, vmax=100, aspect="auto")
    for (i, j), value in np.ndenumerate(values):
        ax.text(j, i, f"{value:.1f}", ha="center", va="center", color="white" if value >= 62 else "#172b47")
    ax.set(xticks=x, xticklabels=list(LABELS.values()), yticks=range(len(categories)),
           yticklabels=[f"{c} (n={len(cohorts[c])})" for c in categories],
           title=f"{title} · PS-EM by input header category")
    plt.setp(ax.get_xticklabels(), rotation=17, ha="right")
    fig.colorbar(cells, ax=ax, label="Micro PS-EM (%)")
    save(fig, figures, "fig09_header_category_heatmap")

    lines = [
        f"# {title} research comparison", "",
        f"- Approved table rows: {len(eligible)} across {len({chunks[k]['source_file'] for k in eligible})} PDFs.",
        f"- Gold SHA-256: `{manifest['gold_sha256']}`.",
        "- Figures use pooled micro results. `metrics.csv` includes separate dev/test scores and unweighted PDF macro results.",
        "- VPM-EM requires exact agreement for all ordered mappings in a row.",
        "- Issuance means KEEP_VERIFIED or RECONCILE. Precision requires a nonzero issuance denominator.",
        "- Figure 07 orders contrasts as Semantic V3 → Pre-HSV, Pre-HSV → v1.1, and v1.0 → v1.1.",
        "- Publication gate bundles applicability verification and delayed publication. The C8 contrast compares two contracts.",
        "- Figure 09 uses a fixed rule over extracted child/parent headers, with opening prioritized ahead of closing and explicit dates.",
        "- Header groups are input proxies and may be affected by OCR. They are independent of predictions.",
        "- Figure 08 is reserved for the Final matched OCR analysis.",
        ("- Figure 03 documents historical Adaptation Gold revisions 91 and 124." if audit else
         "- Figure 03 requires a comparable Gold correction history. The Development figure set reports annotation status in Figure 01."),
        "",
        "## Overall results",
        "",
        "| Method | PS-EM micro | VPM-EM micro | PS-EM macro by PDF | VPM-EM macro by PDF |",
        "|---|---:|---:|---:|---:|",
    ]
    for method, label in LABELS.items():
        ps, vpm = (all_metrics[method, metric] for metric in METRICS)
        lines.append(f"| {label} | {ps['micro_pct']:.2f}% | {vpm['micro_pct']:.2f}% | "
                     f"{ps['macro_pdf_pct']:.2f}% | {vpm['macro_pdf_pct']:.2f}% |")
    lines.append("")
    (batch / "analysis_report.md").write_text("\n".join(lines), encoding="utf-8")
    outputs = [*sorted(figures.glob("*")), batch / "metrics.csv", batch / "analysis_report.md"]
    (batch / "analysis_manifest.json").write_text(json.dumps({
        "run_manifest_sha256": digest(batch / "run_manifest.json"),
        "chunks_sha256": digest(data / "chunks/chunks_clean.jsonl"),
        "audit_manifest_sha256": digest(audit_path) if audit else None,
        "approved_rows": len(eligible), "outputs_sha256": {
            path.relative_to(batch).as_posix(): digest(path) for path in outputs
        },
    }, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
