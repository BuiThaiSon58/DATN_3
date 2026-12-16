"""Paired RQ1/RQ2 diagnostics against the existing, bounded annotations."""

from __future__ import annotations

import importlib.util
import json
from collections import Counter
from pathlib import Path
from statistics import mean

from src.evaluation.ranking_metrics import hit_at_k, ndcg_at_k, recall_at_k, reciprocal_rank
from src.sgstr_integration import canonical_key, evidence_period
from src.utils.io import read_jsonl


CUTOFFS = (1, 5, 10, 20, 30)
PAIRS = (("hard_off", "hard_on"), ("soft_off", "soft_on"))


def evaluate_rq1(rankings, pools, annotations):
    labels = {q: {} for q in pools}
    for row in annotations:
        if row["annotation_status"] != "ANNOTATED":
            continue
        q, k = row["query_id"], row["chunk_id"]
        if k in labels[q] or k not in pools[q]:
            raise ValueError(f"RQ1 duplicate or out-of-pool judgment for {q}/{k}")
        labels[q][k] = int(row["relevance"])
    per_query = {method: [] for method in rankings}
    review = {(q, k): {"query_id": q, "chunk_id": k, "bm25_rank": rank, "selected_by": []}
              for q, pool in pools.items() for rank, k in enumerate(pool, 1) if k not in labels[q]}
    for method, queries in rankings.items():
        for q, ranking in queries.items():
            gold = {k for k, label in labels[q].items() if label > 0}
            for k in ranking:
                if (q, k) in review:
                    review[q, k]["selected_by"].append(method)
            for limit in CUTOFFS:
                selected = ranking[:limit]
                unknown = sum(k not in labels[q] for k in selected)
                per_query[method].append({
                    "query_id": q, "k": limit, "returned": len(selected), "unjudged": unknown,
                    "known_positive_count": len(gold), "known_hit": hit_at_k(selected, gold, limit),
                    "known_recall": recall_at_k(selected, gold, limit), "known_ndcg": ndcg_at_k(selected, gold, limit),
                    "known_rr": reciprocal_rank(selected, gold),
                })
    columns = ("known_hit", "known_recall", "known_ndcg", "known_rr")
    aggregate = {}
    for method, rows in per_query.items():
        aggregate[method] = {}
        for limit in CUTOFFS:
            group = [r for r in rows if r["k"] == limit]
            total, unknown = sum(r["returned"] for r in group), sum(r["unjudged"] for r in group)
            aggregate[method][str(limit)] = {
                **{key: mean(r[key] for r in group) for key in columns},
                "returned": total, "unjudged": unknown, "judged_fraction": (total - unknown) / total if total else None,
            }
    return {"status": "DIAGNOSTIC_KNOWN_RELEVANCE_ONLY", "aggregate": aggregate, "per_query": per_query,
            "paired": paired_metrics(per_query, columns)}, list(review.values())


def paired_metrics(per_query, columns):
    comparisons = {}
    for off, on in PAIRS:
        lhs = {(r["query_id"], r["k"]): r for r in per_query[off]}
        rhs = {(r["query_id"], r["k"]): r for r in per_query[on]}
        if lhs.keys() != rhs.keys():
            raise ValueError(f"Unmatched queries in {off}/{on}")
        at_k = {}
        for limit in CUTOFFS:
            keys = [key for key in lhs if key[1] == limit]
            at_k[str(limit)] = {}
            for field in columns:
                values = [rhs[key][field] - lhs[key][field] for key in keys]
                at_k[str(limit)][field] = {"delta_on_minus_off": mean(values),
                                           "improved_queries": sum(x > 0 for x in values),
                                           "regressed_queries": sum(x < 0 for x in values),
                                           "tied_queries": sum(x == 0 for x in values)}
        comparisons[on.removesuffix("_on")] = at_k
    return comparisons


def load_rq2_evaluator(root: Path):
    path = root / "data/output/rq2/metrics_foundation/rq2_sufficiency.py"
    spec = importlib.util.spec_from_file_location("rq2_sgstr_ablation_evaluator", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def value_mappings(chunks):
    """Expose the current representation, including eligible values left unchanged."""
    mappings = {}
    for row in chunks:
        values = (row.get("context") or {}).get("values") or []
        if not values:
            continue
        records = []
        for i, value in enumerate(values):
            p = evidence_period(value.get("period"))
            key = canonical_key(p)
            if key and "LABEL" not in key and value.get("raw_value"):
                records.append({"value_index": i, "raw_value": value["raw_value"], "period": p})
        mappings[row["chunk_id"]] = records
    return mappings


def _confirmed_source_sets(gold_dir, metric, pools, off):
    sets = []
    for row in read_jsonl(gold_dir / "source_eligibility/temporal_source_adjudication.jsonl"):
        if row["decision"] != "ELIGIBLE_UNIQUE_TEMPORAL_MAPPING":
            continue
        if not all(row.get(k) is True for k in ("source_eligible", "source_row_and_value_match", "pdf_mapping_unique")):
            raise ValueError(f"RQ2 source adjudication not confirmed for {row['blind_id']}")
        k = row["chunk_id"]
        claims = [dict(value_index=c["value_index"], raw_value=c["raw_value"], period=evidence_period(c["source_period"]))
                  for c in row["source_derived_value_period_mapping"]]
        source = {v["value_index"]: v["raw_value"] for v in off.get(k, [])}
        if any(source.get(c["value_index"]) != c["raw_value"] for c in claims):
            raise ValueError(f"RQ2 source adjudication value identity mismatch for {k}")
        sets.append({"source_set_id": row["blind_id"], "query_id": row["query_id"], "unit_id": row["unit_id"],
                     "chunk_ids": [k], "source_verified": True, "source_eligible": True,
                     "adjudication_status": "HUMAN_CONFIRMED", "eligibility_type": "TEMPORAL_RECONSTRUCTION",
                     "conditions": [{"condition_type": "VALUE_PERIOD_MAPPING", "chunk_id": k, "required_value_claims": claims}]})
    return metric.normalize_source_eligibility_rows(sets, allowed_chunk_ids_by_query=pools)


def _stable_supports(supports, before, after):
    """Withhold unchecked groups touched by an edit from both paired arms."""
    def signatures(values):
        return [(v["value_index"], canonical_key(v["period"])) for v in values]

    changes = {k for k, values in after.items() if signatures(values) != signatures(before.get(k, []))}
    stable, withheld = {}, []
    for (q, u), groups in supports.items():
        if groups is None:
            stable[q, u] = None
            continue
        stable[q, u] = []
        for group in groups:
            if changes.intersection(group):
                withheld.append({"query_id": q, "unit_id": u, "chunk_ids": group})
            else:
                stable[q, u].append(group)
    return stable, withheld


def evaluate_rq2(root, rankings, pools, before, after):
    gold_dir = root / "data/gold/rq2"
    manifest = json.loads((gold_dir / "manifest.json").read_text(encoding="utf-8-sig"))
    metric = load_rq2_evaluator(root)
    eligible, excluded = manifest["eligible_query_ids"], manifest["excluded_query_ids"]
    units = metric.normalize_requirements_rows(read_jsonl(gold_dir / "query_requirements.jsonl"))
    support = metric.normalize_support_rows(read_jsonl(gold_dir / "support_annotation/unit_support_draft.jsonl"), support_field="human_support_sets")
    stable, withheld = _stable_supports(support, before, after)
    source = _confirmed_source_sets(gold_dir, metric, pools, before)
    base = dict(ks=CUTOFFS, eligible_query_ids=eligible, excluded_query_ids=excluded,
                required_units_by_query=units, candidate_pools_by_query=pools, official_evaluation=False)
    raw_results, usable_results = {}, {}
    for method, records in rankings.items():
        raw_results[method] = metric.aggregate_rq2_metrics(
            **base, method=method, rankings_by_query=records, support_sets_by_query_unit=support,
        )
        usable_results[method] = metric.aggregate_usable_rq2_metrics(
            **base, method=method, rankings_by_query=records, representation_sets_by_query_unit=stable,
            source_sets_by_query_unit=source, effective_mappings_by_chunk=after if method.endswith("_on") else before,
        )
    recovery = []
    for (q, u), sets in source.items():
        for s in sets:
            def matches(selected, mappings):
                return metric.is_source_set_effective(s, selected, mappings)

            recovery.append({"query_id": q, "unit_id": u, "chunk_ids": list(s["chunk_ids"]),
                             "correct_mapping_off": matches(s["chunk_ids"], before),
                             "correct_mapping_on": matches(s["chunk_ids"], after),
                             "effective_in_top30": {name: matches(r[q], after if name.endswith("_on") else before)
                                                     for name, r in rankings.items()}})
    return {
        "status": "DIAGNOSTIC_EXISTING_SUPPORT_AND_CONFIRMED_TEMPORAL_CLAIMS",
        "official_ready": {k: manifest[k] for k in ("support_mapping_final", "evaluation_ready", "whole_RQ2_gold_final")},
        "representation": raw_results, "usable_confirmed": usable_results,
        "paired_representation": paired_metrics({k: v["per_query_metrics"] for k, v in raw_results.items()},
                                                 ("coverage_at_k", "sufficiency_at_k")),
        "paired_usable_confirmed": paired_metrics({k: v["per_query_metrics"] for k, v in usable_results.items()},
                                                   ("usable_coverage_at_k", "usable_sufficiency_at_k")),
        "representation_groups_withheld_in_both_arms": withheld,
        "confirmed_temporal_claims": recovery,
        "temporal_claim_transitions": dict(Counter(f"{r['correct_mapping_off']}->{r['correct_mapping_on']}" for r in recovery)),
    }
