from __future__ import annotations

import csv
import hashlib
import itertools
import json
import math
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
GOLD = HERE / "gold_worklist.jsonl"
CANDIDATES = HERE / "candidates.jsonl"
CONFIG = HERE / "config.json"
CHUNKS = ROOT / "chunk/benchmark/chunking/chunks_clean.jsonl"
OCR_ROOT = ROOT / "chunk/benchmark/chunking/test/ocr_cache/AAM_Baocaotaichinh_2025_Kiemtoan"


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8-sig").splitlines() if line.strip()]


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def fold(text: str | None) -> str:
    import re
    import unicodedata

    value = unicodedata.normalize("NFD", (text or "").casefold().replace("đ", "d"))
    value = "".join(char for char in value if unicodedata.category(char) != "Mn")
    return re.sub(r"[^a-z0-9]+", " ", value).strip()


def similarity(left: str | None, right: str | None) -> float:
    from difflib import SequenceMatcher

    a, b = fold(left), fold(right)
    return SequenceMatcher(None, a, b).ratio() if a and b else 0.0


def numeric_signature(value: str | None) -> str:
    import re

    raw = (value or "").strip()
    negative = (raw.startswith("(") and raw.endswith(")")) or raw.startswith("-")
    digits = "".join(re.findall(r"\d", raw))
    return ("-" if negative else "") + digits


def numeric_similarity(left: str, right: str) -> float:
    from difflib import SequenceMatcher

    a, b = numeric_signature(left), numeric_signature(right)
    return SequenceMatcher(None, a, b).ratio() if a and b else 0.0


def vertical_bbox_score(left: dict[str, Any] | None, right: dict[str, Any] | None) -> float:
    if not left or not right:
        return 0.0
    intersection = max(0.0, min(float(left["bottom"]), float(right["bottom"])) - max(float(left["top"]), float(right["top"])))
    height = max(1.0, min(float(left["bottom"]) - float(left["top"]), float(right["bottom"]) - float(right["top"])))
    overlap = intersection / height
    lc = (float(left["top"]) + float(left["bottom"])) / 2
    rc = (float(right["top"]) + float(right["bottom"])) / 2
    proximity = math.exp(-abs(lc - rc) / max(1.0, height * 2))
    return min(1.0, 0.7 * overlap + 0.3 * proximity)


def generate_aam_candidates() -> int:
    """Append weight-independent AAM row hypotheses using the same four E1 features."""
    import sys

    if str(ROOT) not in sys.path:
        sys.path.insert(0, str(ROOT))
    from src.parsing.layout_parser import group_words_into_lines
    from src.parsing.table_region_detector import _numeric_words
    from src.schemas.models import OCRWord, PipelineConfig

    gold = [row for row in read_jsonl(GOLD) if row["source_file"] == "AAM_Baocaotaichinh_2025_Kiemtoan.pdf"]
    existing = [row for row in read_jsonl(CANDIDATES) if not row["chunk_id"].startswith("AAM_Baocaotaichinh_2025_Kiemtoan_")]
    missing = gold
    chunk_by_id = {row["chunk_id"]: row for row in read_jsonl(CHUNKS) if row["chunk_id"] in {item["chunk_id"] for item in missing}}
    cfg = PipelineConfig()
    by_page: dict[int, list[dict[str, Any]]] = defaultdict(list)
    for row in missing:
        by_page[int(row["page"])].append(row)
    additions: list[dict[str, Any]] = []
    for page, rows in sorted(by_page.items()):
        matches = sorted(OCR_ROOT.glob(f"p{page:04d}_*.json"))
        if len(matches) != 1:
            raise RuntimeError(f"Expected one OCR cache for AAM page {page}, found {len(matches)}")
        payload = json.loads(matches[0].read_text(encoding="utf-8-sig"))
        words = [OCRWord.from_dict(word) for word in payload["words"]]
        lines = group_words_into_lines(words, cfg.line_y_tolerance_ratio)
        for gold_row in rows:
            chunk = chunk_by_id[gold_row["chunk_id"]]
            context = chunk.get("context") or {}
            expected_values = [str(value.get("raw_value") or "") for value in context.get("values") or []]
            hypotheses = []
            for line_index, line in enumerate(lines):
                numeric = sorted(_numeric_words(line), key=lambda word: word.left)
                if not expected_values or len(numeric) < len(expected_values):
                    continue
                best_words, best_value = [], -1.0
                for start in range(len(numeric) - len(expected_values) + 1):
                    selected = numeric[start:start + len(expected_values)]
                    score = sum(numeric_similarity(a, b.text) for a, b in zip(expected_values, selected, strict=True)) / len(expected_values)
                    if score > best_value:
                        best_words, best_value = selected, score
                first_value = min(word.left for word in best_words)
                label = " ".join(word.text for word in line.words if word.right < first_value).strip(" |:-")
                bbox = {"left": line.left, "top": line.top, "right": line.right, "bottom": line.bottom}
                hypotheses.append({
                    "line_index": line_index,
                    "line_text": line.text,
                    "source_row_label": label,
                    "source_row_bbox": bbox,
                    "source_values": [word.text for word in best_words],
                    "bbox_score": round(vertical_bbox_score((chunk.get("source_location") or {}).get("bbox") or context.get("source_bbox"), bbox), 6),
                    "label_score": round(similarity(context.get("row_label"), label), 6),
                    "value_score": round(max(0.0, best_value), 6),
                    # Table-title similarity is record-level and therefore constant across row hypotheses.
                    "table_title_score": 1.0,
                })
            baseline = (0.25, 0.30, 0.40, 0.05)
            hypotheses.sort(key=lambda h: (-(baseline[0]*h["bbox_score"] + baseline[1]*h["label_score"] + baseline[2]*h["value_score"] + baseline[3]*h["table_title_score"]), h["line_index"]))
            for rank, hypothesis in enumerate(hypotheses[:5], 1):
                hypothesis["rank"] = rank
            additions.append({
                "schema_version": "e1_provisional_fixed_candidate_pool_v1",
                "record_id": gold_row["record_id"],
                "chunk_id": gold_row["chunk_id"],
                "candidate_pool_status": "PROVISIONAL_BASELINE_GENERATED",
                "allowed_use": "FIXED_CANDIDATE_SCORING_AFTER_GOLD_FREEZE",
                "prohibited_claim": "END_TO_END_LOCALIZATION",
                "candidates": hypotheses[:5],
            })
    all_rows = existing + sorted(additions, key=lambda row: row["record_id"])
    CANDIDATES.write_text("".join(json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n" for row in all_rows), encoding="utf-8")
    return len(additions)


def bbox_match(candidate: dict[str, Any], gold: dict[str, Any]) -> bool:
    cb, gb = candidate.get("source_row_bbox"), gold.get("gold_source_bbox")
    if not cb or not gb:
        return False
    if all(int(cb[key]) == int(gb[key]) for key in ("left", "top", "right", "bottom")):
        return True
    return vertical_bbox_score(cb, gb) >= 0.90 and similarity(candidate.get("source_row_label"), gold.get("gold_source_row_text")) >= 0.45


def simplex(step: float) -> list[tuple[float, float, float, float]]:
    units = round(1.0 / step)
    return [(a/units, b/units, c/units, (units-a-b-c)/units)
            for a in range(units + 1) for b in range(units-a + 1) for c in range(units-a-b + 1)]


def fine_simplex(center: tuple[float, ...], step: float = 0.01, radius: float = 0.05) -> list[tuple[float, float, float, float]]:
    values = []
    for weight in center:
        lo, hi = max(0, weight-radius), min(1, weight+radius)
        values.append([round(lo + i*step, 2) for i in range(round((hi-lo)/step)+1)])
    result = set()
    for combo in itertools.product(*values):
        if abs(sum(combo)-1.0) < 1e-9:
            result.add(tuple(float(x) for x in combo))
    return sorted(result)


def evaluate(records: list[dict[str, Any]], weights: tuple[float, ...], threshold: float, margin: float) -> dict[str, Any]:
    correct_top1 = accepted = correct_accepted = wrong_accepted = 0
    per_pdf: dict[str, list[int]] = defaultdict(lambda: [0, 0])
    for row in records:
        scored = []
        for candidate in row["candidates"]:
            score = sum(weights[i] * candidate[field] for i, field in enumerate(("bbox_score", "label_score", "value_score", "table_title_score")))
            scored.append((score, candidate))
        scored.sort(key=lambda item: (-item[0], item[1].get("line_index", 0)))
        if not scored:
            continue
        top_score, top = scored[0]
        is_correct = bbox_match(top, row["gold"])
        correct_top1 += int(is_correct)
        second = scored[1][0] if len(scored) > 1 else None
        passes = (top_score >= threshold and top["value_score"] >= 0.75 and
                  (top["label_score"] >= 0.70 or top["bbox_score"] >= 0.60) and
                  (second is None or top_score-second >= margin))
        if passes:
            accepted += 1
            correct_accepted += int(is_correct)
            wrong_accepted += int(not is_correct)
        bucket = per_pdf[row["gold"]["source_file"]]
        bucket[0] += int(passes and is_correct)
        bucket[1] += 1
    total = len(records)
    return {
        "records": total,
        "top1_accuracy": correct_top1/total if total else 0,
        "acceptance_rate": accepted/total if total else 0,
        "correct_accepted_rate": correct_accepted/total if total else 0,
        "accepted_precision": correct_accepted/accepted if accepted else 1.0,
        "wrong_accepted_rate": wrong_accepted/total if total else 0,
        "accepted": accepted,
        "correct_accepted": correct_accepted,
        "wrong_accepted": wrong_accepted,
        "worst_pdf_correct_accepted_rate": min((good/count for good, count in per_pdf.values()), default=0),
    }


def main() -> None:
    added = generate_aam_candidates()
    config = json.loads(CONFIG.read_text(encoding="utf-8-sig"))
    gold_rows = read_jsonl(GOLD)
    candidate_rows = read_jsonl(CANDIDATES)
    by_chunk = {row["chunk_id"]: row for row in candidate_rows}
    joined = [{**by_chunk[row["chunk_id"]], "gold": row} for row in gold_rows if row["chunk_id"] in by_chunk]
    missing = [row["chunk_id"] for row in gold_rows if row["chunk_id"] not in by_chunk]
    recall = sum(any(bbox_match(candidate, row["gold"]) for candidate in row["candidates"]) for row in joined)
    baseline = (0.25, 0.30, 0.40, 0.05)
    baseline_metrics = evaluate(joined, baseline, 0.80, 0.10)

    weight_trials = []
    for weights in simplex(float(config["search"]["coarse_weight_step"])):
        metrics = evaluate(joined, weights, 0.80, 0.10)
        distance = sum(abs(weights[i]-baseline[i]) for i in range(4))
        weight_trials.append((weights, metrics, distance, "coarse"))
    safe = [trial for trial in weight_trials if trial[1]["wrong_accepted_rate"] <= 0.01]
    coarse_best = max(safe or weight_trials, key=lambda t: (t[1]["correct_accepted_rate"], t[1]["accepted_precision"], t[1]["worst_pdf_correct_accepted_rate"], -t[2]))
    for weights in fine_simplex(coarse_best[0]):
        metrics = evaluate(joined, weights, 0.80, 0.10)
        distance = sum(abs(weights[i]-baseline[i]) for i in range(4))
        weight_trials.append((weights, metrics, distance, "fine"))
    safe = [trial for trial in weight_trials if trial[1]["wrong_accepted_rate"] <= 0.01]
    best_weight = max(safe or weight_trials, key=lambda t: (t[1]["correct_accepted_rate"], t[1]["accepted_precision"], t[1]["worst_pdf_correct_accepted_rate"], -t[2]))

    decision_trials = []
    for threshold in config["search"]["total_score_min_values"]:
        for margin in config["search"]["unique_margin_min_values"]:
            metrics = evaluate(joined, best_weight[0], float(threshold), float(margin))
            decision_trials.append((float(threshold), float(margin), metrics))
    safe_decisions = [trial for trial in decision_trials if trial[2]["wrong_accepted_rate"] <= 0.01]
    best_decision = max(safe_decisions or decision_trials, key=lambda t: (t[2]["correct_accepted_rate"], t[2]["accepted_precision"], t[2]["worst_pdf_correct_accepted_rate"], -abs(t[0]-0.8)-abs(t[1]-0.1)))

    with (HERE / "optimization_results.csv").open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["stage", "bbox_weight", "label_weight", "value_weight", "title_weight", "threshold", "margin", "top1_accuracy", "acceptance_rate", "correct_accepted_rate", "accepted_precision", "wrong_accepted_rate", "worst_pdf_correct_accepted_rate"])
        for weights, metrics, _, stage in weight_trials:
            writer.writerow([stage, *weights, 0.80, 0.10, *(metrics[key] for key in ("top1_accuracy", "acceptance_rate", "correct_accepted_rate", "accepted_precision", "wrong_accepted_rate", "worst_pdf_correct_accepted_rate"))])
        for threshold, margin, metrics in decision_trials:
            writer.writerow(["decision", *best_weight[0], threshold, margin, *(metrics[key] for key in ("top1_accuracy", "acceptance_rate", "correct_accepted_rate", "accepted_precision", "wrong_accepted_rate", "worst_pdf_correct_accepted_rate"))])

    final = best_decision[2]
    result = {
        "schema_version": "e1_optimization_result_v1",
        "status": "DEVELOPMENT_FIXED_CANDIDATE_OPTIMIZATION_COMPLETE",
        "population": {"gold_records": len(gold_rows), "joined_records": len(joined), "missing_candidate_records": missing, "candidate_recall_count": recall, "candidate_recall_rate": recall/len(joined) if joined else 0},
        "baseline": {"weights": dict(zip(("bbox", "row_label", "ordered_values", "table_title"), baseline)), "total_score_min": 0.80, "unique_margin_min": 0.10, "metrics": baseline_metrics},
        "selected": {"weights": dict(zip(("bbox", "row_label", "ordered_values", "table_title"), best_weight[0])), "total_score_min": best_decision[0], "unique_margin_min": best_decision[1], "metrics": final},
        "search": {"coarse_weight_trials": len([x for x in weight_trials if x[3] == "coarse"]), "fine_weight_trials": len([x for x in weight_trials if x[3] == "fine"]), "decision_trials": len(decision_trials)},
        "limitations": ["All records are first-pass UNIQUE_MATCH; NO_MATCH and AMBIGUOUS abstention are not represented.", "Candidate hypotheses are fixed and baseline-generated; results support scoring/acceptance claims only.", "All PDFs are exposed development data; an unseen final test is still required."],
    }
    (HERE / "best_config.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    report = f"""# E1 Weight Optimization Report\n\n## Kết quả chính\n\n- Population Gold: **{len(gold_rows)}** records; joined candidate pool: **{len(joined)}**; missing: **{len(missing)}**.\n- Candidate recall@5: **{recall}/{len(joined)} ({recall/len(joined):.2%})**.\n- Đã bổ sung **{added}** candidate pools AAM trong lần chạy này.\n- Baseline `(0.25, 0.30, 0.40, 0.05)`, threshold `0.80`, margin `0.10`: top-1 accuracy **{baseline_metrics['top1_accuracy']:.2%}**, correct accepted **{baseline_metrics['correct_accepted_rate']:.2%}**, wrong accepted **{baseline_metrics['wrong_accepted_rate']:.2%}**, precision **{baseline_metrics['accepted_precision']:.2%}**.\n- Cấu hình được chọn: weights **{best_weight[0]}**, threshold **{best_decision[0]:.2f}**, margin **{best_decision[1]:.2f}**.\n- Kết quả chọn: top-1 accuracy **{final['top1_accuracy']:.2%}**, acceptance **{final['acceptance_rate']:.2%}**, correct accepted **{final['correct_accepted_rate']:.2%}**, wrong accepted **{final['wrong_accepted_rate']:.2%}**, precision **{final['accepted_precision']:.2%}**.\n\n## Quy trình\n\n1. Join Gold với fixed candidate pool theo `chunk_id`.\n2. Kiểm tra candidate recall@5 bằng bbox dòng nguồn đã xác minh.\n3. Grid search simplex bước `0.05` với các gate E1 giữ nguyên.\n4. Fine search bước `0.01` trong lân cận ±`0.05` của coarse winner.\n5. Giữ weights đã chọn, thử threshold và unique margin đã khai báo trong config.\n6. Chọn cấu hình theo safety-first: wrong accepted ≤ 1%, sau đó tối đa correct accepted, precision, worst-PDF rate và ưu tiên gần baseline.\n\n## Phạm vi kết luận\n\nĐây là development optimization trên candidate pool cố định. Gold hiện chỉ có `UNIQUE_MATCH`, toàn bộ PDF đã được xem trong phát triển, và candidate hypotheses được sinh bởi baseline hiện hành. Vì vậy kết quả chưa chứng minh end-to-end localization hoặc khả năng abstain trên `NO_MATCH`/`AMBIGUOUS`; cần một tập PDF chưa thấy để đánh giá cuối.\n"""
    (HERE / "E1_OPTIMIZATION_REPORT.md").write_text(report, encoding="utf-8")
    run_manifest = {
        "schema_version": "e1_optimization_run_manifest_v1",
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "status": result["status"],
        "inputs": {path.name: sha256(path) for path in (GOLD, CANDIDATES, CONFIG)},
        "outputs": {name: sha256(HERE/name) for name in ("optimization_results.csv", "best_config.json", "E1_OPTIMIZATION_REPORT.md")},
        "aam_candidate_pools_added": added,
        "no_commit_created": True,
    }
    (HERE / "run_manifest.json").write_text(json.dumps(run_manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
