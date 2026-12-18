"""Deterministic post-ranking metrics and diagnostics for frozen candidates."""

from __future__ import annotations

import json
import math
import statistics
from collections import Counter
from pathlib import Path
from typing import Any, Iterable, Mapping, Sequence

from src.utils.io import read_jsonl, write_jsonl


PRIMARY_METRICS = ("mrr", "ndcg_at_5", "hit_at_1", "hit_at_5", "recall_at_5")
DEGRADATION_METRICS = ("mrr", "ndcg_at_5", "hit_at_1", "hit_at_5")


def reciprocal_rank(ranking_ids: Sequence[str], gold_ids: Iterable[str]) -> float:
    """Return the reciprocal rank of the first relevant result, or zero."""
    gold = set(gold_ids)
    for rank, chunk_id in enumerate(ranking_ids, 1):
        if chunk_id in gold:
            return 1.0 / rank
    return 0.0


def hit_at_k(ranking_ids: Sequence[str], gold_ids: Iterable[str], k: int) -> float:
    """Return one when Top-k contains relevant evidence, otherwise zero."""
    _validate_k(k)
    gold = set(gold_ids)
    return float(any(chunk_id in gold for chunk_id in ranking_ids[:k]))


def recall_at_k(ranking_ids: Sequence[str], gold_ids: Iterable[str], k: int) -> float:
    """Return binary relevance recall at k; empty Gold has score zero."""
    _validate_k(k)
    gold = set(gold_ids)
    if not gold:
        return 0.0
    return len(set(ranking_ids[:k]) & gold) / len(gold)


def ndcg_at_k(ranking_ids: Sequence[str], gold_ids: Iterable[str], k: int) -> float:
    """Return binary nDCG at k; IDCG zero is defined to produce zero."""
    _validate_k(k)
    gold = set(gold_ids)
    dcg = sum(
        1.0 / math.log2(rank + 1)
        for rank, chunk_id in enumerate(ranking_ids[:k], 1)
        if chunk_id in gold
    )
    ideal_relevant = min(len(gold), k)
    idcg = sum(1.0 / math.log2(rank + 1) for rank in range(1, ideal_relevant + 1))
    return dcg / idcg if idcg else 0.0


def compute_metric_degradation(
    gold_metrics: Mapping[str, Mapping[str, Any]],
    extracted_metrics: Mapping[str, Mapping[str, Any]],
) -> dict[str, dict[str, float]]:
    """Compute Gold minus Extracted metrics for each shared evaluation view."""
    result: dict[str, dict[str, float]] = {}
    for view in ("all_queries", "candidate_conditional"):
        if view not in gold_metrics or view not in extracted_metrics:
            raise ValueError(f"Missing evaluation view for degradation: {view}")
        values: dict[str, float] = {}
        for metric in DEGRADATION_METRICS:
            gold_value = gold_metrics[view].get(metric)
            extracted_value = extracted_metrics[view].get(metric)
            if not _is_number(gold_value) or not _is_number(extracted_value):
                raise ValueError(f"Missing numeric degradation metric: {view}.{metric}")
            values[metric] = _rounded(float(gold_value) - float(extracted_value))
        result[view] = values
    return result


def _validate_k(k: int) -> None:
    if type(k) is not int or k <= 0:
        raise ValueError(f"k must be a positive integer, got {k!r}")


def _is_number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _rounded(value: float) -> float:
    return round(value, 12)


def _index_query_rows(
    rows: Sequence[Mapping[str, Any]], source_name: str,
) -> tuple[list[str], dict[str, Mapping[str, Any]]]:
    order: list[str] = []
    lookup: dict[str, Mapping[str, Any]] = {}
    for record_number, row in enumerate(rows, 1):
        query_id = row.get("query_id")
        if not isinstance(query_id, str) or not query_id:
            raise ValueError(f"{source_name} record {record_number} has invalid query_id")
        if query_id in lookup:
            raise ValueError(f"{source_name} has duplicate query_id: {query_id}")
        order.append(query_id)
        lookup[query_id] = row
    return order, lookup


def _ranking_ids(
    items: Any,
    *,
    query_id: str,
    source_name: str,
    rank_field: str,
) -> list[str]:
    if not isinstance(items, list):
        raise ValueError(f"{source_name} query {query_id} has no ranking list")
    chunk_ids: list[str] = []
    ranks: list[int] = []
    for position, item in enumerate(items, 1):
        if not isinstance(item, Mapping):
            raise ValueError(f"{source_name} query {query_id} ranking item {position} is invalid")
        chunk_id = item.get("chunk_id")
        rank = item.get(rank_field)
        if not isinstance(chunk_id, str) or not chunk_id:
            raise ValueError(f"{source_name} query {query_id} has invalid chunk_id")
        if type(rank) is not int or rank <= 0:
            raise ValueError(
                f"{source_name} query {query_id} has invalid {rank_field}: {rank!r}"
            )
        chunk_ids.append(chunk_id)
        ranks.append(rank)
    if len(chunk_ids) != len(set(chunk_ids)):
        raise ValueError(f"{source_name} query {query_id} has duplicate chunk_id in ranking")
    if len(ranks) != len(set(ranks)):
        raise ValueError(f"{source_name} query {query_id} has duplicate {rank_field}")
    if ranks != sorted(ranks):
        raise ValueError(f"{source_name} query {query_id} ranking is not ordered by {rank_field}")
    if ranks != list(range(1, len(ranks) + 1)):
        raise ValueError(f"{source_name} query {query_id} {rank_field} is not consecutive")
    return chunk_ids


def _load_gold_evidence(path: Path) -> tuple[list[str], dict[str, tuple[str, ...]]]:
    rows = read_jsonl(path)
    order, indexed = _index_query_rows(rows, str(path))
    gold: dict[str, tuple[str, ...]] = {}
    for query_id in order:
        values = indexed[query_id].get("gold_evidence")
        if not isinstance(values, list) or not all(
            isinstance(chunk_id, str) and chunk_id for chunk_id in values
        ):
            raise ValueError(f"Gold evidence for {query_id} must be a list of chunk_id strings")
        if len(values) != len(set(values)):
            raise ValueError(f"Gold evidence for {query_id} contains duplicate chunk_id")
        gold[query_id] = tuple(values)
    return order, gold


def _load_bm25_rankings(
    path: Path,
) -> tuple[list[str], dict[str, list[str]], dict[str, dict[str, int]]]:
    rows = read_jsonl(path)
    query_order, indexed = _index_query_rows(rows, str(path))
    rankings: dict[str, list[str]] = {}
    rank_maps: dict[str, dict[str, int]] = {}
    for query_id in query_order:
        ranking = _ranking_ids(
            indexed[query_id].get("candidates"),
            query_id=query_id,
            source_name=str(path),
            rank_field="rank",
        )
        rankings[query_id] = ranking
        rank_maps[query_id] = {
            chunk_id: rank for rank, chunk_id in enumerate(ranking, 1)
        }
    return query_order, rankings, rank_maps


def _validate_query_set(
    actual_order: Sequence[str], expected_order: Sequence[str], source_name: str,
) -> None:
    actual = set(actual_order)
    expected = set(expected_order)
    unknown = sorted(actual - expected)
    missing = sorted(expected - actual)
    if unknown:
        raise ValueError(f"{source_name} contains unknown query_id values: {unknown}")
    if missing:
        raise ValueError(f"{source_name} is missing query_id values: {missing}")


def _validate_original_rank(
    item: Mapping[str, Any],
    *,
    query_id: str,
    source_name: str,
    bm25_rank_map: Mapping[str, int],
) -> None:
    chunk_id = str(item.get("chunk_id"))
    original_rank = item.get("original_rank")
    if type(original_rank) is not int or original_rank <= 0:
        raise ValueError(
            f"{source_name} query {query_id} has invalid original_rank for {chunk_id}"
        )
    if bm25_rank_map.get(chunk_id) != original_rank:
        raise ValueError(
            f"{source_name} query {query_id} original_rank disagrees with BM25 for {chunk_id}"
        )


def _load_method_output(
    path: Path,
    *,
    kind: str,
    expected_queries: Sequence[str],
    bm25_rankings: Mapping[str, Sequence[str]],
    bm25_rank_maps: Mapping[str, Mapping[str, int]],
) -> tuple[dict[str, list[str]], dict[str, Mapping[str, Any]]]:
    if kind not in {"hard", "soft"}:
        raise ValueError(f"Unknown ranking output kind: {kind}")
    rows = read_jsonl(path)
    order, indexed = _index_query_rows(rows, str(path))
    _validate_query_set(order, expected_queries, str(path))
    rankings: dict[str, list[str]] = {}

    for query_id in expected_queries:
        row = indexed[query_id]
        ranking_items = row.get("ranking")
        ranking = _ranking_ids(
            ranking_items,
            query_id=query_id,
            source_name=str(path),
            rank_field="final_rank",
        )
        pool_ids = set(bm25_rankings[query_id])
        ranking_ids = set(ranking)
        if not ranking_ids <= pool_ids:
            raise ValueError(f"{path} query {query_id} ranks chunk_id outside frozen pool")
        for item in ranking_items:
            _validate_original_rank(
                item,
                query_id=query_id,
                source_name=str(path),
                bm25_rank_map=bm25_rank_maps[query_id],
            )

        if kind == "soft":
            if ranking_ids != pool_ids:
                raise ValueError(f"{path} query {query_id} does not rank every frozen candidate")
        else:
            filtered = row.get("filtered_candidates")
            if not isinstance(filtered, list):
                raise ValueError(f"{path} query {query_id} has no filtered_candidates list")
            filtered_ids: list[str] = []
            for position, item in enumerate(filtered, 1):
                if not isinstance(item, Mapping):
                    raise ValueError(
                        f"{path} query {query_id} filtered item {position} is invalid"
                    )
                chunk_id = item.get("chunk_id")
                if not isinstance(chunk_id, str) or not chunk_id:
                    raise ValueError(f"{path} query {query_id} has invalid filtered chunk_id")
                filtered_ids.append(chunk_id)
                _validate_original_rank(
                    item,
                    query_id=query_id,
                    source_name=str(path),
                    bm25_rank_map=bm25_rank_maps[query_id],
                )
            if len(filtered_ids) != len(set(filtered_ids)):
                raise ValueError(f"{path} query {query_id} has duplicate filtered chunk_id")
            if ranking_ids & set(filtered_ids):
                raise ValueError(f"{path} query {query_id} repeats a ranked candidate as filtered")
            if ranking_ids | set(filtered_ids) != pool_ids:
                raise ValueError(f"{path} query {query_id} does not account for the frozen pool")
        rankings[query_id] = ranking
    return rankings, indexed


def _per_query_record(
    method: str,
    query_id: str,
    ranking: Sequence[str],
    gold_ids: Sequence[str],
    frozen_ranking: Sequence[str],
) -> dict[str, Any]:
    gold = set(gold_ids)
    rank_lookup = {chunk_id: rank for rank, chunk_id in enumerate(ranking, 1)}
    ordered_gold = sorted(gold)
    gold_ranks = sorted(rank_lookup[chunk_id] for chunk_id in gold if chunk_id in rank_lookup)
    return {
        "method": method,
        "query_id": query_id,
        "candidate_answerable": bool(gold & set(frozen_ranking)),
        "gold_count": len(gold),
        "gold_ids": ordered_gold,
        "ranking_size": len(ranking),
        "gold_ranks": gold_ranks,
        "gold_rank_audit": [
            {"chunk_id": chunk_id, "rank": rank_lookup.get(chunk_id)}
            for chunk_id in ordered_gold
        ],
        "best_gold_rank": min(gold_ranks) if gold_ranks else None,
        "rr": _rounded(reciprocal_rank(ranking, gold)),
        "hit_at_1": hit_at_k(ranking, gold, 1),
        "hit_at_5": hit_at_k(ranking, gold, 5),
        "recall_at_5": _rounded(recall_at_k(ranking, gold, 5)),
        "ndcg_at_5": _rounded(ndcg_at_k(ranking, gold, 5)),
    }


def _aggregate(
    method: str,
    evaluation_view: str,
    records: Sequence[Mapping[str, Any]],
) -> dict[str, Any]:
    if not records:
        return {
            "method": method,
            "evaluation_view": evaluation_view,
            "num_queries": 0,
            **{metric: 0.0 for metric in PRIMARY_METRICS},
        }
    return {
        "method": method,
        "evaluation_view": evaluation_view,
        "num_queries": len(records),
        **{
            metric: _rounded(
                sum(
                    float(record["rr" if metric == "mrr" else metric])
                    for record in records
                ) / len(records)
            )
            for metric in PRIMARY_METRICS
        },
    }


def _evaluate_method(
    method: str,
    rankings: Mapping[str, Sequence[str]],
    gold: Mapping[str, Sequence[str]],
    query_order: Sequence[str],
    bm25_rankings: Mapping[str, Sequence[str]],
    candidate_answerable: set[str],
) -> tuple[dict[str, dict[str, Any]], list[dict[str, Any]]]:
    records = [
        _per_query_record(
            method, query_id, rankings[query_id], gold[query_id], bm25_rankings[query_id]
        )
        for query_id in query_order
    ]
    conditional = [
        record for record in records if record["query_id"] in candidate_answerable
    ]
    return {
        "all_queries": _aggregate(method, "all_queries", records),
        "candidate_conditional": _aggregate(
            method, "candidate_conditional", conditional
        ),
    }, records


def _hard_diagnostics(
    method: str,
    rows: Mapping[str, Mapping[str, Any]],
    gold: Mapping[str, Sequence[str]],
    query_order: Sequence[str],
    bm25_rank_maps: Mapping[str, Mapping[str, int]],
) -> dict[str, Any]:
    gold_in_pool = 0
    survived = 0
    failed_fields: Counter[str] = Counter()
    audit: list[dict[str, Any]] = []
    filtered_count = 0

    for query_id in query_order:
        row = rows[query_id]
        ranked_ids = {item["chunk_id"] for item in row["ranking"]}
        filtered = row["filtered_candidates"]
        filtered_count += len(filtered)
        filtered_by_id = {item["chunk_id"]: item for item in filtered}
        for item in filtered:
            fields = item.get("failed_fields")
            if not isinstance(fields, list) or not all(isinstance(field, str) for field in fields):
                raise ValueError(
                    f"Hard output {method} query {query_id} has invalid failed_fields"
                )
            failed_fields.update(fields)

        for chunk_id in gold[query_id]:
            bm25_rank = bm25_rank_maps[query_id].get(chunk_id)
            if bm25_rank is None:
                continue
            gold_in_pool += 1
            if chunk_id in ranked_ids:
                survived += 1
                continue
            item = filtered_by_id.get(chunk_id)
            if item is None:
                raise ValueError(
                    f"Hard output {method} lost Gold chunk without a filtered audit record: "
                    f"{query_id}/{chunk_id}"
                )
            audit.append({
                "query_id": query_id,
                "chunk_id": chunk_id,
                "original_rank": item["original_rank"],
                "failed_fields": list(item["failed_fields"]),
            })

    filtered_gold = gold_in_pool - survived
    return {
        "method": method,
        "filtered_candidate_count": filtered_count,
        "failed_field_counts": dict(sorted(failed_fields.items())),
        "gold_in_frozen_pool": gold_in_pool,
        "gold_survived_hard": survived,
        "gold_filtered_by_hard": filtered_gold,
        "gold_survival_rate": _rounded(survived / gold_in_pool) if gold_in_pool else 0.0,
        "filtered_gold_audit": audit,
    }


def _summary(values: Sequence[float]) -> tuple[float | None, float | None]:
    if not values:
        return None, None
    return _rounded(statistics.fmean(values)), _rounded(statistics.median(values))


def _soft_diagnostics(
    method: str,
    rows: Mapping[str, Mapping[str, Any]],
    gold: Mapping[str, Sequence[str]],
    query_order: Sequence[str],
    bm25_rank_maps: Mapping[str, Mapping[str, int]],
) -> dict[str, Any]:
    rank_changes: list[int] = []
    rank_audit: list[dict[str, Any]] = []
    relevant_scores: list[float] = []
    non_relevant_scores: list[float] = []
    non_relevant_perfect = 0

    for query_id in query_order:
        gold_ids = set(gold[query_id])
        ranking = rows[query_id]["ranking"]
        final_rank_map = {item["chunk_id"]: item["final_rank"] for item in ranking}
        for chunk_id in gold_ids:
            bm25_rank = bm25_rank_maps[query_id].get(chunk_id)
            if bm25_rank is None:
                continue
            soft_rank = final_rank_map.get(chunk_id)
            if soft_rank is None:
                raise ValueError(
                    f"Soft output {method} lost frozen Gold chunk: {query_id}/{chunk_id}"
                )
            change = bm25_rank - soft_rank
            rank_changes.append(change)
            rank_audit.append({
                "query_id": query_id,
                "chunk_id": chunk_id,
                "bm25_rank": bm25_rank,
                "soft_rank": soft_rank,
                "rank_change": change,
            })

        for item in ranking:
            score = item.get("provenance_score")
            if not _is_number(score):
                raise ValueError(
                    f"Soft output {method} query {query_id} has invalid provenance_score"
                )
            numeric_score = float(score)
            if item["chunk_id"] in gold_ids:
                relevant_scores.append(numeric_score)
            else:
                non_relevant_scores.append(numeric_score)
                if numeric_score == 1.0:
                    non_relevant_perfect += 1

    mean_relevant, median_relevant = _summary(relevant_scores)
    mean_non_relevant, median_non_relevant = _summary(non_relevant_scores)
    mean_change, median_change = _summary([float(value) for value in rank_changes])
    rank_audit.sort(key=lambda item: (query_order.index(item["query_id"]), item["bm25_rank"]))
    return {
        "method": method,
        "gold_in_frozen_pool": len(rank_changes),
        "gold_promoted": sum(change > 0 for change in rank_changes),
        "gold_unchanged": sum(change == 0 for change in rank_changes),
        "gold_demoted": sum(change < 0 for change in rank_changes),
        "mean_gold_rank_change": mean_change,
        "median_gold_rank_change": median_change,
        "gold_rank_change_audit": rank_audit,
        "provenance_score_diagnostic": {
            "relevant_candidate_count": len(relevant_scores),
            "non_relevant_candidate_count": len(non_relevant_scores),
            "mean_relevant_provenance_score": mean_relevant,
            "median_relevant_provenance_score": median_relevant,
            "mean_non_relevant_provenance_score": mean_non_relevant,
            "median_non_relevant_provenance_score": median_non_relevant,
            "non_relevant_with_provenance_score_1": non_relevant_perfect,
        },
    }


def _write_json(path: Path, value: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(value, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
        newline="\n",
    )


def evaluate_rankings(
    *,
    frozen_pool_path: Path,
    gold_evidence_path: Path,
    output_dir: Path,
    hard_output_paths: Mapping[str, Path] | None = None,
    soft_output_paths: Mapping[str, Path] | None = None,
) -> dict[str, Any]:
    """Evaluate completed BM25/Hard/Soft rankings and write auditable outputs."""
    hard_paths = dict(hard_output_paths or {})
    soft_paths = dict(soft_output_paths or {})
    overlap = set(hard_paths) & set(soft_paths)
    if overlap:
        raise ValueError(f"Method names used for both Hard and Soft outputs: {sorted(overlap)}")

    query_order, bm25_rankings, bm25_rank_maps = _load_bm25_rankings(frozen_pool_path)
    gold_order, gold = _load_gold_evidence(gold_evidence_path)
    _validate_query_set(gold_order, query_order, str(gold_evidence_path))
    candidate_answerable = {
        query_id for query_id in query_order
        if set(gold[query_id]) & set(bm25_rankings[query_id])
    }

    method_rankings: dict[str, dict[str, list[str]]] = {"bm25": bm25_rankings}
    hard_rows: dict[str, dict[str, Mapping[str, Any]]] = {}
    soft_rows: dict[str, dict[str, Mapping[str, Any]]] = {}
    for method, path in hard_paths.items():
        rankings, rows = _load_method_output(
            path,
            kind="hard",
            expected_queries=query_order,
            bm25_rankings=bm25_rankings,
            bm25_rank_maps=bm25_rank_maps,
        )
        method_rankings[method] = rankings
        hard_rows[method] = rows
    for method, path in soft_paths.items():
        rankings, rows = _load_method_output(
            path,
            kind="soft",
            expected_queries=query_order,
            bm25_rankings=bm25_rankings,
            bm25_rank_maps=bm25_rank_maps,
        )
        method_rankings[method] = rankings
        soft_rows[method] = rows

    metrics_output: dict[str, Any] = {
        "evaluation_policy": {
            "relevance": "binary Gold Evidence membership",
            "empty_gold_query_metrics": 0.0,
            "candidate_conditional_subset": (
                "queries with at least one Gold Evidence chunk in the frozen BM25 pool"
            ),
            "gold_used_for_ranking": False,
        },
        "query_counts": {
            "total_queries": len(query_order),
            "candidate_answerable_queries": len(candidate_answerable),
            "candidate_miss_queries": len(query_order) - len(candidate_answerable),
        },
    }
    per_query: list[dict[str, Any]] = []
    method_metrics: dict[str, dict[str, dict[str, Any]]] = {}
    for method, rankings in method_rankings.items():
        aggregates, records = _evaluate_method(
            method,
            rankings,
            gold,
            query_order,
            bm25_rankings,
            candidate_answerable,
        )
        metrics_output[method] = aggregates
        method_metrics[method] = aggregates
        per_query.extend(records)

    degradation: dict[str, Any] = {}
    for family in ("hard", "soft"):
        gold_name = f"{family}_gold"
        extracted_name = f"{family}_extracted"
        if gold_name in method_metrics and extracted_name in method_metrics:
            degradation[family] = compute_metric_degradation(
                method_metrics[gold_name], method_metrics[extracted_name]
            )
    metrics_output["metric_degradation"] = degradation

    hard_diagnostics = {
        method: _hard_diagnostics(
            method, rows, gold, query_order, bm25_rank_maps
        )
        for method, rows in hard_rows.items()
    }
    soft_diagnostics = {
        method: _soft_diagnostics(
            method, rows, gold, query_order, bm25_rank_maps
        )
        for method, rows in soft_rows.items()
    }

    _write_json(output_dir / "ranking_metrics.json", metrics_output)
    write_jsonl(output_dir / "per_query_metrics.jsonl", per_query)
    _write_json(output_dir / "hard_diagnostics.json", hard_diagnostics)
    _write_json(output_dir / "soft_diagnostics.json", soft_diagnostics)
    return metrics_output
