"""Paired RQ1/RQ2 diagnostics against the existing, bounded annotations."""

from __future__ import annotations

import hashlib
import json
from collections import Counter
from datetime import date
from pathlib import Path
from statistics import mean

from experiments.rq2.metrics import rq2_sufficiency
from src.settings import profile, repo_path

from experiments.rq1.metrics.ranking_metrics import hit_at_k, ndcg_at_k, recall_at_k, reciprocal_rank
from src.sgstr.integration import canonical_key, evidence_period
from src.utils.io import read_jsonl


CUTOFFS = tuple(profile("experiments/rq2")["cutoffs"])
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


def _temporal_identity(row):
    claims = row["source_derived_value_period_mapping"]
    if not claims:
        raise ValueError("RQ2 v2 temporal mapping is empty")
    normalized = []
    for c in claims:
        index, column = c["value_index"], c["source_column_ordinal"]
        source_period = evidence_period(c["source_period"])
        period = canonical_key(source_period)
        if (type(index) is not int or index < 0 or type(column) is not int or column < 0
                or c.get("selector_type") != "CONTEXT_VALUE_INDEX"
                or not isinstance(c.get("raw_value"), str) or not c["raw_value"]
                or not period or "LABEL" in period):
            raise ValueError("Invalid RQ2 v2 value selector, column, value or canonical period")
        if source_period["type"] == "RANGE":
            if date.fromisoformat(source_period["start"]) > date.fromisoformat(source_period["end"]):
                raise ValueError("RQ2 v2 source period starts after it ends")
        else:
            date.fromisoformat(source_period.get("date") or source_period.get("end"))
        normalized.append((index, column, c["raw_value"], period))
    if len({c[0] for c in normalized}) != len(normalized) or len({c[1] for c in normalized}) != len(normalized):
        raise ValueError("Duplicate RQ2 v2 value selector or source column")
    fields = ("query_id", "unit_id", "chunk_id", "source_file", "source_page", "metric", "scope", "unit", "source_row")
    values = tuple(row[f] for f in fields)
    if any(not isinstance(v, str) or not v.strip() for f, v in zip(fields, values) if f != "source_page"):
        raise ValueError("Missing RQ2 v2 temporal identity")
    if type(row["source_page"]) is not int or row["source_page"] < 1:
        raise ValueError("Invalid RQ2 v2 source page")
    return values, tuple(sorted(normalized))


def _confirmed_source_sets(adjudications, metric, pools, off, *, policy_version="1.0",
                           approvals=None, requirements=None, frozen_chunks=None):
    if policy_version not in {"1.0", "2.0"}:
        raise ValueError(f"Unsupported RQ2 annotation policy {policy_version!r}")
    approval_by_id = {}
    if policy_version == "2.0":
        if approvals is None or requirements is None or frozen_chunks is None:
            raise ValueError("RQ2 v2 requires temporal approval ledger, frozen units and frozen chunks")
        for d in approvals:
            ref = d["adjudication_id"]
            if not isinstance(ref, str) or not ref.strip() or ref in approval_by_id:
                raise ValueError("Missing or duplicate RQ2 temporal approval ID")
            approval_by_id[ref] = d
    sets = []
    for row in read_jsonl(adjudications):
        if policy_version == "2.0" and ("decision" not in row or "proposed_decision" in row):
            raise ValueError("RQ2 v2 temporal input must contain release decisions rather than draft proposals")
        if row["decision"] != "ELIGIBLE_UNIQUE_TEMPORAL_MAPPING":
            continue
        if policy_version == "2.0":
            if row.get("annotation_status") != "HUMAN_APPROVED":
                raise ValueError(f"RQ2 v2 temporal mapping lacks human approval for {row['blind_id']}")
            ref = (row.get("human_approval") or {}).get("adjudication_ref")
            decision = approval_by_id.get(ref, {})
            if (decision.get("scope") != "TEMPORAL_SOURCE" or decision.get("decision") != "APPROVE"
                    or decision.get("reviewer_type") != "HUMAN"
                    or any(not isinstance(decision.get(k), str) or not decision[k].strip()
                           for k in ("reviewer", "date", "decision_source", "reason"))):
                raise ValueError(f"RQ2 v2 temporal approval reference is missing or invalid for {row['blind_id']}")
            date.fromisoformat(decision["date"])
            if _temporal_identity(row) != _temporal_identity(decision["target"]):
                raise ValueError(f"RQ2 v2 temporal approval target mismatch for {row['blind_id']}")
            if row["unit_id"] not in requirements.get(row["query_id"], ()):
                raise ValueError(f"RQ2 v2 temporal unit is outside frozen requirements for {row['blind_id']}")
            chunk = frozen_chunks.get(row["chunk_id"], {})
            context = chunk.get("context", {})
            if (row["source_file"] != chunk.get("source_file") or row["source_page"] != chunk.get("page")
                    or row["scope"] != chunk.get("document_metadata", {}).get("scope")
                    or row["unit"] != context.get("unit")
                    or row["source_row"] != context.get("row_label")
                    or row["metric"] != (context.get("code") or context.get("row_label"))):
                raise ValueError(f"RQ2 v2 temporal mapping differs from frozen representation for {row['blind_id']}")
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


def _stable_supports(supports, before, after, *other_variants):
    """Withhold unchecked groups touched by an edit from both paired arms."""
    def signatures(values):
        return [(v["value_index"], canonical_key(v["period"])) for v in values]

    changes = {k for variant in (after, *other_variants) for k, values in variant.items()
               if signatures(values) != signatures(before.get(k, []))}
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


def evaluate_rq2(root, rankings, pools, before, after, *, other_variants=(), gold_dir=None, official=False):
    gold_dir = Path(gold_dir) if gold_dir is not None else root / profile("paths")["rq2_gold"]
    settings = profile("experiments/rq2")
    manifest = json.loads((gold_dir / settings["manifest"]).read_text(encoding="utf-8-sig"))
    version = manifest.get("annotation_policy_version")
    if version is None:
        if manifest.get("version") != 1:
            raise ValueError("RQ2 Gold must declare its annotation policy version")
        version = "1.0"
    if version not in {"1.0", "2.0"} or (manifest.get("version") in {2, "2", "2.0"} and version != "2.0"):
        raise ValueError(f"Unsupported or inconsistent RQ2 annotation policy {version!r}")
    approvals = frozen_chunks = None
    if version == "2.0":
        if manifest.get("status") != "FROZEN" or manifest.get("evaluation_ready") is not True:
            raise ValueError("RQ2 v2 evaluation requires a frozen, evaluation-ready release")
        files = [settings[key] for key in ("requirements", "support", "source_eligibility")]
        files.append("temporal_approvals.jsonl")
        corpus = root / profile("paths")["chunks"]
        for file, path, expected in [
            *((f, gold_dir / f, manifest.get("outputs_sha256", {}).get(f)) for f in files),
            ("frozen corpus", corpus, manifest.get("corpus_sha256")),
        ]:
            if not expected or hashlib.sha256(path.read_bytes()).hexdigest() != expected:
                raise ValueError(f"RQ2 v2 frozen checksum missing or mismatched: {file}")
        approvals = read_jsonl(gold_dir / "temporal_approvals.jsonl")
        frozen_chunks = {row["chunk_id"]: row for row in read_jsonl(corpus)}
    if official:
        from experiments.rq2.release_validation import verified_manifest
        manifest = verified_manifest(root, gold_dir, manifest, pools)
    metric = rq2_sufficiency
    eligible, excluded = manifest["eligible_query_ids"], manifest["excluded_query_ids"]
    units = metric.normalize_requirements_rows(read_jsonl(gold_dir / settings["requirements"]))
    support = metric.normalize_support_rows(read_jsonl(gold_dir / settings["support"]), support_field="human_support_sets")
    # Keep the same representation support in all arms of a multi-version comparison.
    stable, withheld = _stable_supports(support, before, after, *other_variants)
    source = _confirmed_source_sets(gold_dir / settings["source_eligibility"], metric, pools, before,
                                    policy_version=version, approvals=approvals, requirements=units,
                                    frozen_chunks=frozen_chunks)
    base = dict(ks=CUTOFFS, eligible_query_ids=eligible, excluded_query_ids=excluded,
                required_units_by_query=units, candidate_pools_by_query=pools, official_evaluation=official,
                official_manifest=manifest if official else None, expected_pool_size=100 if official else None)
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
        "status": "OFFICIAL_FROZEN_TOP100" if official else "DIAGNOSTIC_EXISTING_SUPPORT_AND_CONFIRMED_TEMPORAL_CLAIMS",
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
