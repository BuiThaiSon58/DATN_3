"""RQ1c P1-P3 downstream impact, ranking evaluation, and method validation.

This script never mutates the frozen pool. It builds in-memory provenance views from
the hash-locked SG-STR decisions, then calls the repository's existing Hard/Soft
implementations and ranking evaluator.
"""

from __future__ import annotations

import copy
import hashlib
import importlib.util
import inspect
import json
import random
import sys
import tempfile
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Iterable, Mapping

PROJECT_ROOT = Path(__file__).resolve().parents[4]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import config
from src.evaluation.ranking_metrics import evaluate_rankings
from src.hard_filtering.hard_filter import run_hard_filtering
from src.soft_reranking.soft_reranker import run_soft_reranking
from src.utils.provenance_matching import period_key


ROOT = PROJECT_ROOT
OUT = Path(__file__).resolve().parent
POOL = ROOT / "data/output/rq1/shared/v2/query_candidates_v2.jsonl"
LOCK = ROOT / "data/output/rq1/shared/v2/query_candidates_v2.lock.json"
QUERIES = ROOT / "data/queries/queries.jsonl"
GOLD_EVIDENCE = ROOT / "data/gold/rq1/gold_evidence.jsonl"
CANDIDATE_GOLD = ROOT / "data/gold/rq1/candidate_provenance.jsonl"
AUDIT_EXP = ROOT / "data/gold/rq1/rq1c_audit/experiment"
FINAL_DECISIONS = AUDIT_EXP / "rq1c_final_decisions.jsonl"
SOURCE_EVIDENCE = AUDIT_EXP / "rq1c_source_evidence.jsonl"
RQ1C_RUNNER = AUDIT_EXP / "run_rq1c.py"
RQ1B = ROOT / "data/output/rq1/rq1b/v2"
RQ1A = ROOT / "data/output/rq1/rq1a/v2"

SGSTR_VIEW = OUT / "sgstr_provenance_view.jsonl"
ABLATION_DECISIONS = OUT / "ablation_decisions.jsonl"
INFERENCE_MANIFEST = OUT / "inference_manifest.json"
HARD_SGSTR = OUT / "hard_filtering_sgstr.jsonl"
SOFT_SGSTR = OUT / "soft_reranking_sgstr.jsonl"
EVAL_DIR = OUT / "evaluation"
PAIR_IMPACT = OUT / "pair_impact.jsonl"
ABLATION_SUMMARY = OUT / "ablation_summary.json"
DOWNSTREAM_SUMMARY = OUT / "downstream_summary.json"
FINAL_MANIFEST = OUT / "manifest.json"

EXPECTED_POOL = "0560bb6ff6efc7e7a1c4450e49284a9d93cb1fc9c1f14d1d7fe541ad2351f678"
EXPECTED_LOCK = "68e4731663c4bb80f0c582a9312914ec70ee489f5f114991b734daafd4714d2a"
VARIANTS = ("extracted", "v1_no_c7_c8", "c7_only", "c8_only", "c7_c8_final")


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def write_jsonl(path: Path, rows: Iterable[Mapping[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\n") as stream:
        for row in rows:
            stream.write(json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n")


def write_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def assert_frozen_integrity() -> dict[str, str]:
    hashes = {"pool": sha256(POOL), "lock": sha256(LOCK)}
    if hashes != {"pool": EXPECTED_POOL, "lock": EXPECTED_LOCK}:
        raise RuntimeError(f"Frozen artifact hash mismatch: {hashes}")
    return hashes


def load_rq1c_runner() -> Any:
    spec = importlib.util.spec_from_file_location("rq1c_frozen_runner", RQ1C_RUNNER)
    if spec is None or spec.loader is None:
        raise RuntimeError("Cannot load frozen RQ1c runner")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def tuple_keys(value: Iterable[Iterable[str]]) -> list[tuple[str, ...]]:
    return sorted(tuple(str(part) for part in item) for item in value)


def key_to_period(key: tuple[str, ...]) -> dict[str, str]:
    if len(key) == 2 and key[0] == "POINT_IN_TIME":
        return {"type": key[0], "label": key[1], "date": key[1], "source": "RQ1C_SG_STR"}
    if len(key) == 3 and key[0] in {"RANGE", "QUARTER", "HALF_YEAR", "YEAR"}:
        return {
            "type": key[0], "label": f"{key[1]}/{key[2]}",
            "start": key[1], "end": key[2], "source": "RQ1C_SG_STR",
        }
    if len(key) == 3 and key[1] == "LABEL":
        return {"type": key[0], "label": key[2], "source": "RQ1C_SG_STR"}
    raise ValueError(f"Unsupported canonical period key: {key}")


def apply_period_view(
    pool: list[dict[str, Any]], final_keys: Mapping[str, list[tuple[str, ...]]],
) -> list[dict[str, Any]]:
    """Clone the pool and replace only candidate evidence_periods in memory."""
    updated = copy.deepcopy(pool)
    for query_row in updated:
        for candidate in query_row.get("candidates") or []:
            chunk_id = str(candidate.get("chunk_id"))
            if chunk_id not in final_keys:
                raise RuntimeError(f"Missing period view for {chunk_id}")
            context = candidate.setdefault("context", {})
            context["evidence_periods"] = [key_to_period(key) for key in final_keys[chunk_id]]
    return updated


def build_variant_decisions(
    unique_candidates: Mapping[str, dict[str, Any]],
    source_evidence: Mapping[str, dict[str, Any]],
    final_decisions: Mapping[str, dict[str, Any]],
    rq1c: Any,
) -> dict[str, dict[str, dict[str, Any]]]:
    """Build Gold-blind decision views for baseline and safety-rule ablations."""
    variants: dict[str, dict[str, dict[str, Any]]] = {name: {} for name in VARIANTS}
    for chunk_id, candidate in unique_candidates.items():
        final_row = final_decisions[chunk_id]
        original = tuple_keys(final_row["original_period_keys"])
        predicted = tuple_keys(final_row["predicted_source_period_keys"])
        evidence = source_evidence.get(chunk_id) or {}
        e1, e2 = evidence.get("e1"), evidence.get("e2")

        def decide(use_c7: bool, use_c8: bool) -> tuple[str, str]:
            if candidate.get("chunk_type") != "table_row":
                return "SKIP", "UNSUPPORTED_NON_TABLE_CHUNK"
            if not e1 or not e2:
                return "ABSTAIN", "MISSING_SOURCE_FILE_OR_PAGE"
            if e1.get("status") != "PASS":
                return "ABSTAIN", str(e1.get("failure_reason") or "E1_FAILED")
            if e2.get("status") != "PASS" or not predicted:
                return "ABSTAIN", str(e2.get("failure_reason") or "E2_EMPTY_RESULT")
            if use_c8:
                c8 = rq1c.c8_parent_group_coverage(e2)
                if not c8["passed"]:
                    return "ABSTAIN", str(c8["reason"])
            if use_c7:
                c7 = rq1c.c7_child_parent_conflict(e2)
                if not c7["passed"]:
                    return "ABSTAIN", str(c7["reason"])
            if predicted == original:
                return "KEEP_VERIFIED", "SOURCE_PERIODS_AGREE_WITH_EXTRACTED"
            return "RECONCILE", "SOURCE_PERIODS_DIFFER_FROM_EXTRACTED"

        decisions = {
            "extracted": ("KEEP_BASELINE", "EXTRACTED_BASELINE"),
            "v1_no_c7_c8": decide(False, False),
            "c7_only": decide(True, False),
            "c8_only": decide(False, True),
            "c7_c8_final": (str(final_row["decision"]), str(final_row["reason"])),
        }
        for variant, (decision, reason) in decisions.items():
            keys = predicted if decision == "RECONCILE" else original
            variants[variant][chunk_id] = {
                "variant": variant,
                "chunk_id": chunk_id,
                "document_id": candidate.get("document_id"),
                "chunk_type": candidate.get("chunk_type"),
                "decision": decision,
                "reason": reason,
                "original_period_keys": original,
                "predicted_source_period_keys": predicted,
                "final_period_keys": keys,
            }
    return variants


def flatten_hard(rows: list[dict[str, Any]]) -> dict[tuple[str, str], dict[str, Any]]:
    result: dict[tuple[str, str], dict[str, Any]] = {}
    for query in rows:
        for item in query["ranking"] + query["filtered_candidates"]:
            result[(query["query_id"], item["chunk_id"])] = item
    return result


def flatten_soft(rows: list[dict[str, Any]]) -> dict[tuple[str, str], dict[str, Any]]:
    return {
        (query["query_id"], item["chunk_id"]): item
        for query in rows for item in query["ranking"]
    }


def candidate_gold_keys(row: Mapping[str, Any]) -> list[tuple[str, ...]]:
    provenance = row.get("gold_provenance") or {}
    keys = {period_key(item) for item in provenance.get("evidence_periods") or []}
    return sorted(key for key in keys if key is not None)


def evaluate_variant_candidates(
    records: Mapping[str, dict[str, Any]], gold: Mapping[str, dict[str, Any]],
) -> dict[str, Any]:
    rows = [row for row in records.values() if row["chunk_type"] == "table_row"]
    counts = Counter(row["decision"] for row in records.values())
    mismatches = 0
    correct_before = 0
    corrected = 0
    false_corrections = 0
    wrong_reconciliations = 0
    per_document: dict[str, Counter[str]] = defaultdict(Counter)
    for row in rows:
        gold_keys = candidate_gold_keys(gold[row["chunk_id"]])
        original = tuple_keys(row["original_period_keys"])
        final = tuple_keys(row["final_period_keys"])
        originally_correct = original == gold_keys
        finally_correct = final == gold_keys
        document = str(row.get("document_id"))
        per_document[document]["table_candidates"] += 1
        if originally_correct:
            correct_before += 1
            per_document[document]["correct_before"] += 1
        else:
            mismatches += 1
            per_document[document]["mismatches"] += 1
        if row["decision"] == "RECONCILE" and not originally_correct and finally_correct:
            corrected += 1
            per_document[document]["corrected"] += 1
        if row["decision"] == "RECONCILE" and originally_correct and not finally_correct:
            false_corrections += 1
            per_document[document]["false_corrections"] += 1
        if row["decision"] == "RECONCILE" and not finally_correct:
            wrong_reconciliations += 1
    return {
        "decision_counts": dict(sorted(counts.items())),
        "table_candidate_count": len(rows),
        "table_temporally_correct_before": correct_before,
        "table_mismatch_count": mismatches,
        "corrected_mismatches": corrected,
        "false_corrections": false_corrections,
        "wrong_reconciliations": wrong_reconciliations,
        "per_document": {key: dict(value) for key, value in sorted(per_document.items())},
    }


def run_rankers(
    queries: list[dict[str, Any]], pool_view: list[dict[str, Any]],
    hard_path: Path | None, soft_path: Path | None,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    hard = run_hard_filtering(
        queries, pool_view, provenance_mode="extracted",
        candidate_provenance_path=CANDIDATE_GOLD, output_path=hard_path,
    )
    soft = run_soft_reranking(
        queries, pool_view, provenance_mode="extracted",
        candidate_provenance_path=CANDIDATE_GOLD,
        soft_lambda=config.SOFT_LAMBDA,
        field_weights=config.PROVENANCE_FIELD_WEIGHTS,
        output_path=soft_path,
    )
    return hard, soft


def build_pair_impact(
    pool: list[dict[str, Any]], queries: list[dict[str, Any]],
    gold_evidence: Mapping[str, set[str]], reconciled: set[str],
    hard_before: list[dict[str, Any]], hard_after: list[dict[str, Any]],
    soft_before: list[dict[str, Any]], soft_after: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    query_map = {row["query_id"]: row for row in queries}
    hb, ha = flatten_hard(hard_before), flatten_hard(hard_after)
    sb, sa = flatten_soft(soft_before), flatten_soft(soft_after)
    impact: list[dict[str, Any]] = []
    for query_row in pool:
        query_id = query_row["query_id"]
        required = query_map[query_id]["required_fields"]
        for candidate in query_row["candidates"]:
            chunk_id = candidate["chunk_id"]
            if chunk_id not in reconciled:
                continue
            before_hard, after_hard = hb[(query_id, chunk_id)], ha[(query_id, chunk_id)]
            before_soft, after_soft = sb[(query_id, chunk_id)], sa[(query_id, chunk_id)]
            if not before_hard["kept"] and after_hard["kept"]:
                hard_transition = "FILTERED_TO_KEPT"
            elif before_hard["kept"] and not after_hard["kept"]:
                hard_transition = "KEPT_TO_FILTERED"
            else:
                hard_transition = "UNCHANGED"
            soft_delta = int(before_soft["final_rank"]) - int(after_soft["final_rank"])
            impact.append({
                "query_id": query_id,
                "chunk_id": chunk_id,
                "bm25_rank": candidate["rank"],
                "is_gold_evidence": chunk_id in gold_evidence[query_id],
                "required_fields": required,
                "evidence_periods_required": "evidence_periods" in required,
                "evidence_match_before": before_soft["field_matches"].get("evidence_periods"),
                "evidence_match_after": after_soft["field_matches"].get("evidence_periods"),
                "hard_before_kept": before_hard["kept"],
                "hard_after_kept": after_hard["kept"],
                "hard_transition": hard_transition,
                "hard_failed_fields_before": before_hard.get("failed_fields", []),
                "hard_failed_fields_after": after_hard.get("failed_fields", []),
                "soft_rank_before": before_soft["final_rank"],
                "soft_rank_after": after_soft["final_rank"],
                "soft_rank_delta_positive_is_promotion": soft_delta,
                "provenance_score_before": before_soft["provenance_score"],
                "provenance_score_after": after_soft["provenance_score"],
            })
    return sorted(impact, key=lambda row: (row["query_id"], row["bm25_rank"], row["chunk_id"]))


def paired_bootstrap(
    per_query_path: Path, before: str, after: str, *, seed: int = 20261020,
    samples: int = 10_000,
) -> dict[str, Any]:
    rows = read_jsonl(per_query_path)
    by_method = {
        method: {row["query_id"]: row for row in rows if row["method"] == method and row["candidate_answerable"]}
        for method in (before, after)
    }
    query_ids = sorted(set(by_method[before]) & set(by_method[after]))
    metrics = ("rr", "ndcg_at_5", "hit_at_1", "hit_at_5", "recall_at_5")
    rng = random.Random(seed)
    result: dict[str, Any] = {"seed": seed, "samples": samples, "query_count": len(query_ids), "metrics": {}}
    for metric in metrics:
        deltas = [float(by_method[after][qid][metric]) - float(by_method[before][qid][metric]) for qid in query_ids]
        boot = []
        for _ in range(samples):
            boot.append(sum(deltas[rng.randrange(len(deltas))] for _ in deltas) / len(deltas))
        boot.sort()
        result["metrics"][metric] = {
            "mean_delta": sum(deltas) / len(deltas),
            "bootstrap_95_ci": [boot[int(0.025 * samples)], boot[int(0.975 * samples) - 1]],
            "queries_improved": sum(value > 0 for value in deltas),
            "queries_unchanged": sum(value == 0 for value in deltas),
            "queries_worsened": sum(value < 0 for value in deltas),
        }
    return result


def function_ref(function: Any) -> str:
    lines, start = inspect.getsourcelines(function)
    return f"run_downstream_evaluation.py:{start}-{start + len(lines) - 1}"


def fmt(value: float) -> str:
    return f"{value:.6f}"


def metric_table(metrics: Mapping[str, Any], methods: list[str], view: str) -> str:
    lines = ["| Method | MRR | nDCG@5 | Hit@1 | Hit@5 | Recall@5 |", "|---|---:|---:|---:|---:|---:|"]
    for method in methods:
        row = metrics[method][view]
        lines.append(
            f"| `{method}` | {fmt(row['mrr'])} | {fmt(row['ndcg_at_5'])} | "
            f"{fmt(row['hit_at_1'])} | {fmt(row['hit_at_5'])} | {fmt(row['recall_at_5'])} |"
        )
    return "\n".join(lines)


def write_reports(summary: Mapping[str, Any]) -> None:
    pair = summary["pair_impact"]
    ranking = summary["ranking"]
    ablation = summary["ablation"]
    pair_rows = read_jsonl(PAIR_IMPACT)
    chunk_rollup: dict[str, Counter[str]] = defaultdict(Counter)
    for row in pair_rows:
        stats = chunk_rollup[row["chunk_id"]]
        stats["pairs"] += 1
        stats["gold_pairs"] += int(row["is_gold_evidence"])
        stats["hard_recovered"] += int(row["hard_transition"] == "FILTERED_TO_KEPT")
        stats["soft_promoted"] += int(row["soft_rank_delta_positive_is_promotion"] > 0)
    chunk_lines = [
        f"| `{chunk_id}` | {stats['pairs']} | {stats['gold_pairs']} | "
        f"{stats['hard_recovered']} | {stats['soft_promoted']} |"
        for chunk_id, stats in sorted(chunk_rollup.items())
    ]
    pair_lines = [
        f"| {row['query_id']} | `{row['chunk_id']}` | {row['bm25_rank']} | "
        f"{'Y' if row['is_gold_evidence'] else 'N'} | "
        f"{row['evidence_match_before']} → {row['evidence_match_after']} | "
        f"{row['hard_transition']} | {row['soft_rank_before']} → {row['soft_rank_after']} |"
        for row in pair_rows
    ]
    pair_report = f"""# RQ1c — Pair Impact Report

## Kết luận

`OBSERVED`: 37 reconciled chunks xuất hiện trong **{pair['pair_count']} query–candidate pairs** thuộc **{pair['query_count']} queries**. Trong đó có {pair['gold_pair_count']} Gold pairs và {pair['non_gold_pair_count']} non-Gold pairs.

| Pair-level outcome | Count |
|---|---:|
| Evidence-period compatibility thay đổi | {pair['evidence_match_changed']} |
| Hard `FILTERED_TO_KEPT` | {pair['hard_filtered_to_kept']} |
| Hard `KEPT_TO_FILTERED` | {pair['hard_kept_to_filtered']} |
| Hard không đổi | {pair['hard_unchanged']} |
| Soft promoted | {pair['soft_promoted']} |
| Soft unchanged | {pair['soft_unchanged']} |
| Soft demoted | {pair['soft_demoted']} |

Trong Gold pairs bị tác động, {pair['gold_hard_recovered']} được Hard SG-STR khôi phục; {pair['gold_hard_lost']} Gold pair đang được giữ bị mất. Với non-Gold pairs, {pair['non_gold_hard_newly_kept']} được Hard giữ mới. Đây là ảnh hưởng matcher, không tự động đồng nghĩa answer relevance.

## Phương pháp

Pair universe được join từ frozen Top-30 và đúng 37 chunk có final decision `RECONCILE`. Candidate periods chỉ được thay bằng source-derived final keys trong một deep-copied in-memory view ({summary['code_refs']['apply_period_view']}); pool gốc không bị sửa. Pair transitions được tính bằng cách so cùng `(query_id, chunk_id)` giữa RQ1b Extracted và SG-STR ({summary['code_refs']['build_pair_impact']}).

Hard dùng conjunction trên query-specific required fields (`src/hard_filtering/hard_filter.py:29-85`); Soft dùng cùng field matches, lambda 0,5 và equal field weights (`src/soft_reranking/soft_reranker.py:46-110`). Vì vậy một reconciled chunk chỉ ảnh hưởng temporal score khi query yêu cầu `evidence_periods`.

## Phân bố chunk và query

- Reconciled chunks: 37.
- Affected pairs: {pair['pair_count']}.
- Affected queries: {pair['query_count']}.
- Pairs yêu cầu `evidence_periods`: {pair['evidence_required_pairs']}.
- Mean Soft rank delta trên affected pairs: {pair['mean_soft_rank_delta']:.3f} (dương là promotion).

Chi tiết đủ {pair['pair_count']} pairs nằm trong `pair_impact.jsonl`; mỗi dòng chứa BM25 rank, Gold membership, temporal compatibility trước/sau, Hard transition và Soft rank delta.

## Rollup theo 37 reconciled chunks

| Chunk | Pairs | Gold pairs | Hard recovered | Soft promoted |
|---|---:|---:|---:|---:|
{chr(10).join(chunk_lines)}

## Danh sách 80 query–candidate pairs

| Query | Chunk | BM25 | Gold | Evidence match | Hard transition | Soft rank |
|---|---|---:|:---:|---|---|---|
{chr(10).join(pair_lines)}

## Giới hạn

- Gold membership chỉ dùng hậu kiểm pair impact, không dùng sinh period.
- Non-Gold promotion không đồng nghĩa false answer; Gold labels là binary evidence membership trong pool.
- Ảnh hưởng chỉ đo trên frozen Top-30, không đo retrieval ngoài pool.
"""
    (OUT / "RQ1c_PAIR_IMPACT_REPORT.md").write_text(pair_report, encoding="utf-8", newline="\n")

    methods = ["bm25", "hard_gold", "hard_extracted", "hard_sgstr", "soft_gold", "soft_extracted", "soft_sgstr"]
    ranking_report = f"""# RQ1c — Ranking Evaluation

## Thiết lập

Hard/Soft SG-STR gọi trực tiếp implementation hiện hành của repository. Chỉ `context.evidence_periods` trong in-memory candidate view được thay cho 37 `RECONCILE`; `KEEP_VERIFIED`, `ABSTAIN` và `SKIP` giữ extracted periods. Không chạy lại chunking hoặc BM25.

- Queries: 87; candidate-answerable: 65; candidate-miss: 22.
- Frozen pairs: 2.610; Top-N: 30.
- Soft lambda: 0,5; năm field weights đều bằng 1.
- RQ1b baseline reproduction: Hard={ranking['rq1b_reproduction']['hard_equal']}, Soft={ranking['rq1b_reproduction']['soft_equal']}.
- Evaluator dùng binary Gold Evidence membership và candidate-conditional view như code tại `src/evaluation/ranking_metrics.py:516-619`.

## Kết quả trên 87 queries

{metric_table(ranking['metrics'], methods, 'all_queries')}

## Kết quả candidate-conditional trên 65 queries

{metric_table(ranking['metrics'], methods, 'candidate_conditional')}

## SG-STR so với RQ1b Extracted

| Family | Metric | RQ1b Extracted | SG-STR | Delta |
|---|---|---:|---:|---:|
{chr(10).join(ranking['delta_rows'])}

Hard Gold-pair survival tăng từ {ranking['hard_gold_survival_before']}/97 lên {ranking['hard_gold_survival_after']}/97, tức khôi phục ròng {ranking['hard_gold_survival_after'] - ranking['hard_gold_survival_before']} Gold pairs. Soft Gold rank audit: promoted/unchanged/demoted so với BM25 là {ranking['soft_sgstr_diagnostics']['gold_promoted']}/{ranking['soft_sgstr_diagnostics']['gold_unchanged']}/{ranking['soft_sgstr_diagnostics']['gold_demoted']}.

Paired bootstrap 10.000 mẫu trên 65 candidate-answerable queries cho delta SG-STR − Extracted được lưu trong `downstream_summary.json`. Đây là uncertainty mô tả trên cùng benchmark, không khắc phục development exposure.

| Family | Metric | Mean delta | Bootstrap 95% CI | Improved / Same / Worse queries |
|---|---|---:|---|---:|
{chr(10).join(
    f"| {family.title()} | `{metric}` | {values['mean_delta']:+.6f} | "
    f"[{values['bootstrap_95_ci'][0]:+.6f}, {values['bootstrap_95_ci'][1]:+.6f}] | "
    f"{values['queries_improved']} / {values['queries_unchanged']} / {values['queries_worsened']} |"
    for family in ('hard', 'soft')
    for metric, values in ranking['bootstrap'][family]['metrics'].items()
)}

## Kết luận

`OBSERVED`: SG-STR cải thiện Hard/Soft so với RQ1b Extracted trên frozen benchmark nhưng không đạt oracle Gold provenance. Các metric phải được đọc cùng pair-level non-Gold promotions và giới hạn không có independent holdout.
"""
    (OUT / "RQ1c_RANKING_EVALUATION.md").write_text(ranking_report, encoding="utf-8", newline="\n")

    variant_lines = []
    for name in VARIANTS:
        row = ablation["variants"][name]
        candidate = row["candidate"]
        hard = row["ranking"]["hard_candidate_conditional"]
        soft = row["ranking"]["soft_candidate_conditional"]
        variant_lines.append(
            f"| `{name}` | {candidate['decision_counts'].get('RECONCILE', 0)} | "
            f"{candidate['corrected_mismatches']} | {candidate['false_corrections']} | "
            f"{fmt(hard['mrr'])} | {fmt(hard['recall_at_5'])} | "
            f"{fmt(soft['mrr'])} | {fmt(soft['recall_at_5'])} |"
        )
    final_documents = ablation["variants"]["c7_c8_final"]["candidate"]["per_document"]
    document_lines = [
        f"| `{document}` | {values.get('mismatches', 0)} | "
        f"{values.get('corrected', 0)} | {values.get('false_corrections', 0)} |"
        for document, values in final_documents.items()
    ]
    validation_report = f"""# RQ1c — Method Validation

## Baseline và ablation

Các ablation decisions được tạo Gold-blind từ cùng frozen E1/E2 source evidence ({summary['code_refs']['build_variant_decisions']}). Gold chỉ được mở sau khi variant outputs đã được ghi và hash trong `inference_manifest.json`.

| Variant | Reconcile | Corrected mismatch | False correction | Hard MRR | Hard Recall@5 | Soft MRR | Soft Recall@5 |
|---|---:|---:|---:|---:|---:|---:|---:|
{chr(10).join(variant_lines)}

Interpretation:

- `extracted`: RQ1b temporal provenance, không reconciliation.
- `v1_no_c7_c8`: E1/E2 + selective decision nhưng bỏ cả hai safety constraints.
- `c7_only`: chỉ áp dụng child–parent conflict gate.
- `c8_only`: chỉ áp dụng parent-group coverage gate.
- `c7_c8_final`: SG-STR cuối cùng, thứ tự C8 → C7.

`OBSERVED`: V1 tạo {ablation['variants']['v1_no_c7_c8']['candidate']['false_corrections']} false corrections. C7-only và C8-only được đánh giá riêng để xác định liệu mỗi gate có chặn failure mode đã biết; kết quả chi tiết và per-document counts nằm trong `ablation_summary.json`.

Trên failure pattern hiện có, **C7-only và C8-only đều chặn đủ bốn false corrections** và cho cùng candidate/ranking metrics với final C7+C8. V1 và final cũng có cùng ranking metrics trong benchmark này dù V1 làm sai bốn candidate vốn đúng; bốn thay đổi sai đó không làm đổi các Gold ranking metrics được báo cáo. Điều này cho thấy ranking metrics một mình không thay thế được safety evaluation trên matched candidates.

### Phân bố final correction theo document

| Document | Table mismatches | Corrected | False corrections |
|---|---:|---:|---:|
{chr(10).join(document_lines)}

## Kiểm tra dữ liệu độc lập

- PDF trong repository: {ablation['independent_data']['pdf_count']}.
- Source PDFs xuất hiện trong frozen pool: {ablation['independent_data']['pool_source_pdf_count']}.
- PDF độc lập ngoài frozen benchmark: {ablation['independent_data']['independent_pdf_count']}.
- Trạng thái confirmatory holdout: **{ablation['independent_data']['status']}**.

Không có independent PDF/query holdout để kiểm chứng generalization. Do development cases, gate cases và full evaluation đều đến từ tám PDF hiện tại, kết quả P3 vẫn là exploratory. Không được gọi leave-one-document aggregation trên cùng rule-development corpus là external validation.

## Robustness và uncertainty

Paired bootstrap trên query metrics được thực hiện bằng seed {ranking['bootstrap']['seed']} và {ranking['bootstrap']['samples']} resamples ({summary['code_refs']['paired_bootstrap']}). Candidate-level change từ Extracted sang final SG-STR là 37 mismatch được sửa và 0 candidate vốn đúng bị làm sai; tuy nhiên đây vẫn là in-sample paired result.

## Hạn chế

1. Không có independent holdout; `MISSING` chứ không được nội suy bằng Gold hiện tại.
2. Chỉ 37 reconciliations và chỉ ba document đóng góp correct reconciliations.
3. 148 abstentions cho thấy coverage còn thấp; 136 liên quan incomplete temporal hypotheses.
4. Text EMPTY/PARTIAL mismatches nằm ngoài C1 hiện tại.
5. Gold Evidence đánh giá ranking là binary và không đo answer correctness hay sufficiency.
6. Ablation dùng cùng E1/E2 outputs đã góp phần phát hiện failure mode; không phải preregistered test.
7. C7/C8 contribution trên source patterns mới vẫn chưa được xác minh độc lập.

## Phán quyết

`OBSERVED`: C7/C8 giữ 37 correct reconciliations và loại false corrections quan sát được. Ranking cải thiện so với RQ1b Extracted nhưng còn khoảng cách với Gold-provenance oracle.

`UNKNOWN`: precision, coverage và ranking gain trên document/company/time mới. Trước claim confirmatory cần đóng băng runner/hash và thu independent holdout chứa cả source determinate lẫn genuinely ambiguous tables.
"""
    (OUT / "RQ1c_METHOD_VALIDATION.md").write_text(validation_report, encoding="utf-8", newline="\n")


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    pre_hashes = assert_frozen_integrity()
    pool = read_jsonl(POOL)
    queries = read_jsonl(QUERIES)
    decisions = {row["chunk_id"]: row for row in read_jsonl(FINAL_DECISIONS)}
    evidence = {row["chunk_id"]: row for row in read_jsonl(SOURCE_EVIDENCE)}
    unique_candidates: dict[str, dict[str, Any]] = {}
    for query_row in pool:
        for candidate in query_row["candidates"]:
            unique_candidates.setdefault(candidate["chunk_id"], candidate)
    if len(pool) != 87 or sum(len(row["candidates"]) for row in pool) != 2610:
        raise RuntimeError("Unexpected frozen pool dimensions")
    if set(unique_candidates) != set(decisions) or len(decisions) != 841:
        raise RuntimeError("RQ1c decision universe does not match frozen pool")

    rq1c = load_rq1c_runner()
    variants = build_variant_decisions(unique_candidates, evidence, decisions, rq1c)
    view_rows = [variants["c7_c8_final"][chunk_id] for chunk_id in sorted(unique_candidates)]
    ablation_rows = [variants[name][chunk_id] for name in VARIANTS for chunk_id in sorted(unique_candidates)]
    write_jsonl(SGSTR_VIEW, view_rows)
    write_jsonl(ABLATION_DECISIONS, ablation_rows)
    inference_manifest = {
        "method_version": "RQ1C_DOWNSTREAM_P1_P2_P3_V1",
        "phase": "VARIANT_INFERENCE_COMPLETE_BEFORE_CANDIDATE_GOLD_ACCESS",
        "query_or_candidate_gold_used_to_generate_periods": False,
        "script_sha256": sha256(Path(__file__)),
        "pool_sha256": pre_hashes["pool"],
        "lock_sha256": pre_hashes["lock"],
        "rq1c_decisions_sha256": sha256(FINAL_DECISIONS),
        "source_evidence_sha256": sha256(SOURCE_EVIDENCE),
        "outputs": {SGSTR_VIEW.name: sha256(SGSTR_VIEW), ABLATION_DECISIONS.name: sha256(ABLATION_DECISIONS)},
    }
    write_json(INFERENCE_MANIFEST, inference_manifest)

    final_keys = {chunk_id: row["final_period_keys"] for chunk_id, row in variants["c7_c8_final"].items()}
    final_pool = apply_period_view(pool, final_keys)
    hard_sgstr, soft_sgstr = run_rankers(queries, final_pool, HARD_SGSTR, SOFT_SGSTR)
    baseline_hard, baseline_soft = run_rankers(queries, pool, None, None)
    saved_hard = read_jsonl(RQ1B / "hard_filtering_extracted.jsonl")
    saved_soft = read_jsonl(RQ1B / "soft_reranking_extracted.jsonl")
    reproduction = {"hard_equal": baseline_hard == saved_hard, "soft_equal": baseline_soft == saved_soft}
    if not all(reproduction.values()):
        raise RuntimeError(f"RQ1b baseline reproduction failed: {reproduction}")

    metrics = evaluate_rankings(
        frozen_pool_path=POOL, gold_evidence_path=GOLD_EVIDENCE, output_dir=EVAL_DIR,
        hard_output_paths={
            "hard_gold": RQ1A / "hard_filtering_gold.jsonl",
            "hard_extracted": RQ1B / "hard_filtering_extracted.jsonl",
            "hard_sgstr": HARD_SGSTR,
        },
        soft_output_paths={
            "soft_gold": RQ1A / "soft_reranking_gold.jsonl",
            "soft_extracted": RQ1B / "soft_reranking_extracted.jsonl",
            "soft_sgstr": SOFT_SGSTR,
        },
    )

    gold_evidence = {row["query_id"]: set(row["gold_evidence"]) for row in read_jsonl(GOLD_EVIDENCE)}
    reconciled = {row["chunk_id"] for row in decisions.values() if row["decision"] == "RECONCILE"}
    pair_rows = build_pair_impact(
        pool, queries, gold_evidence, reconciled,
        baseline_hard, hard_sgstr, baseline_soft, soft_sgstr,
    )
    write_jsonl(PAIR_IMPACT, pair_rows)

    # Candidate Gold is opened only after Gold-blind variant views are materialized and hashed.
    candidate_gold = {row["chunk_id"]: row for row in read_jsonl(CANDIDATE_GOLD)}
    variant_summary: dict[str, Any] = {}
    with tempfile.TemporaryDirectory(prefix="rq1c_ablation_") as temp_name:
        temp_root = Path(temp_name)
        for name in VARIANTS:
            keys = {chunk_id: row["final_period_keys"] for chunk_id, row in variants[name].items()}
            view = apply_period_view(pool, keys)
            hard_path, soft_path = temp_root / f"hard_{name}.jsonl", temp_root / f"soft_{name}.jsonl"
            run_rankers(queries, view, hard_path, soft_path)
            eval_path = temp_root / f"eval_{name}"
            variant_metrics = evaluate_rankings(
                frozen_pool_path=POOL, gold_evidence_path=GOLD_EVIDENCE, output_dir=eval_path,
                hard_output_paths={f"hard_{name}": hard_path},
                soft_output_paths={f"soft_{name}": soft_path},
            )
            variant_summary[name] = {
                "candidate": evaluate_variant_candidates(variants[name], candidate_gold),
                "ranking": {
                    "hard_all_queries": variant_metrics[f"hard_{name}"]["all_queries"],
                    "hard_candidate_conditional": variant_metrics[f"hard_{name}"]["candidate_conditional"],
                    "soft_all_queries": variant_metrics[f"soft_{name}"]["all_queries"],
                    "soft_candidate_conditional": variant_metrics[f"soft_{name}"]["candidate_conditional"],
                },
            }

    pool_sources = {candidate["source_file"] for row in pool for candidate in row["candidates"]}
    pdf_sources = {path.name for path in (ROOT / "data/pdf").glob("*.pdf")}
    independent = sorted(pdf_sources - pool_sources)
    ablation_summary = {
        "classification": "POSTHOC_BASELINE_ABLATION",
        "variants": variant_summary,
        "independent_data": {
            "pdf_count": len(pdf_sources),
            "pool_source_pdf_count": len(pool_sources),
            "independent_pdf_count": len(independent),
            "independent_pdf_files": independent,
            "status": "AVAILABLE" if independent else "MISSING",
        },
    }
    write_json(ABLATION_SUMMARY, ablation_summary)

    pair_counts = Counter(row["hard_transition"] for row in pair_rows)
    soft_deltas = [row["soft_rank_delta_positive_is_promotion"] for row in pair_rows]
    gold_pairs = [row for row in pair_rows if row["is_gold_evidence"]]
    non_gold_pairs = [row for row in pair_rows if not row["is_gold_evidence"]]
    hard_diag = json.loads((EVAL_DIR / "hard_diagnostics.json").read_text(encoding="utf-8"))
    soft_diag = json.loads((EVAL_DIR / "soft_diagnostics.json").read_text(encoding="utf-8"))
    delta_rows = []
    for family in ("hard", "soft"):
        before, after = f"{family}_extracted", f"{family}_sgstr"
        for metric_name in ("mrr", "ndcg_at_5", "hit_at_1", "hit_at_5", "recall_at_5"):
            old = metrics[before]["candidate_conditional"][metric_name]
            new = metrics[after]["candidate_conditional"][metric_name]
            delta_rows.append(f"| {family.title()} | `{metric_name}` | {old:.6f} | {new:.6f} | {new-old:+.6f} |")
    bootstrap = {
        "seed": 20261020,
        "samples": 10_000,
        "hard": paired_bootstrap(EVAL_DIR / "per_query_metrics.jsonl", "hard_extracted", "hard_sgstr"),
        "soft": paired_bootstrap(EVAL_DIR / "per_query_metrics.jsonl", "soft_extracted", "soft_sgstr"),
    }
    summary = {
        "pair_impact": {
            "reconciled_chunk_count": len(reconciled),
            "pair_count": len(pair_rows),
            "query_count": len({row["query_id"] for row in pair_rows}),
            "gold_pair_count": len(gold_pairs),
            "non_gold_pair_count": len(non_gold_pairs),
            "evidence_required_pairs": sum(row["evidence_periods_required"] for row in pair_rows),
            "evidence_match_changed": sum(row["evidence_match_before"] != row["evidence_match_after"] for row in pair_rows),
            "hard_filtered_to_kept": pair_counts["FILTERED_TO_KEPT"],
            "hard_kept_to_filtered": pair_counts["KEPT_TO_FILTERED"],
            "hard_unchanged": pair_counts["UNCHANGED"],
            "soft_promoted": sum(delta > 0 for delta in soft_deltas),
            "soft_unchanged": sum(delta == 0 for delta in soft_deltas),
            "soft_demoted": sum(delta < 0 for delta in soft_deltas),
            "mean_soft_rank_delta": sum(soft_deltas) / len(soft_deltas),
            "gold_hard_recovered": sum(row["hard_transition"] == "FILTERED_TO_KEPT" for row in gold_pairs),
            "gold_hard_lost": sum(row["hard_transition"] == "KEPT_TO_FILTERED" for row in gold_pairs),
            "non_gold_hard_newly_kept": sum(row["hard_transition"] == "FILTERED_TO_KEPT" for row in non_gold_pairs),
        },
        "ranking": {
            "rq1b_reproduction": reproduction,
            "metrics": {key: value for key, value in metrics.items() if key not in {"evaluation_policy", "query_counts", "metric_degradation"}},
            "query_counts": metrics["query_counts"],
            "delta_rows": delta_rows,
            "hard_gold_survival_before": hard_diag["hard_extracted"]["gold_survived_hard"],
            "hard_gold_survival_after": hard_diag["hard_sgstr"]["gold_survived_hard"],
            "soft_sgstr_diagnostics": soft_diag["soft_sgstr"],
            "bootstrap": bootstrap,
        },
        "ablation": ablation_summary,
        "code_refs": {
            "apply_period_view": function_ref(apply_period_view),
            "build_variant_decisions": function_ref(build_variant_decisions),
            "build_pair_impact": function_ref(build_pair_impact),
            "paired_bootstrap": function_ref(paired_bootstrap),
        },
    }
    write_json(DOWNSTREAM_SUMMARY, summary)
    write_reports(summary)

    post_hashes = assert_frozen_integrity()
    outputs = [
        SGSTR_VIEW, ABLATION_DECISIONS, INFERENCE_MANIFEST, HARD_SGSTR, SOFT_SGSTR,
        EVAL_DIR / "ranking_metrics.json", EVAL_DIR / "per_query_metrics.jsonl",
        EVAL_DIR / "hard_diagnostics.json", EVAL_DIR / "soft_diagnostics.json",
        PAIR_IMPACT, ABLATION_SUMMARY, DOWNSTREAM_SUMMARY,
        OUT / "RQ1c_PAIR_IMPACT_REPORT.md", OUT / "RQ1c_RANKING_EVALUATION.md",
        OUT / "RQ1c_METHOD_VALIDATION.md",
    ]
    manifest = {
        "phase": "RQ1C_P1_P2_P3_COMPLETE",
        "frozen_integrity_pre": pre_hashes,
        "frozen_integrity_post": post_hashes,
        "frozen_artifacts_unchanged": pre_hashes == post_hashes,
        "input_hashes": {
            "queries": sha256(QUERIES), "gold_evidence": sha256(GOLD_EVIDENCE),
            "candidate_gold": sha256(CANDIDATE_GOLD), "rq1c_final_decisions": sha256(FINAL_DECISIONS),
            "rq1c_source_evidence": sha256(SOURCE_EVIDENCE),
        },
        "script_sha256": sha256(Path(__file__)),
        "output_hashes": {path.relative_to(OUT).as_posix(): sha256(path) for path in outputs},
    }
    write_json(FINAL_MANIFEST, manifest)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
