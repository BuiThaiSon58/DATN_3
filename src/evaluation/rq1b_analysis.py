"""Freeze reproducible RQ1b error analysis and paired statistical tests.

This module is post-ranking analysis only. It reads frozen inputs and existing
RQ1b outputs, writes to a separate directory, and never mutates canonical Gold,
the candidate pool, or ranking outputs.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import random
import shutil
import subprocess
import tempfile
import unicodedata
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from statistics import fmean
from typing import Any, Iterable, Mapping, Sequence

from src.parsing.evidence_period_parser import extract_period_candidates
from src.utils.provenance_matching import (
    PROVENANCE_FIELDS,
    build_extracted_candidate_provenance,
    compute_field_matches,
    normalize_provenance,
    period_key,
)


PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_OUTPUT_DIR = PROJECT_ROOT / "data" / "output" / "v2" / "error_analysis_rq1b"
RANDOM_SEED = 20260921
RESAMPLES = 20_000
ALPHA = 0.05

INPUT_PATHS = {
    "queries": PROJECT_ROOT / "data" / "queries" / "queries.jsonl",
    "pool": PROJECT_ROOT / "data" / "output" / "query_candidates_v2.jsonl",
    "pool_lock": PROJECT_ROOT / "data" / "output" / "query_candidates_v2.lock.json",
    "candidate_provenance": PROJECT_ROOT / "data" / "gold" / "candidate_provenance.jsonl",
    "candidate_annotations": PROJECT_ROOT / "data" / "gold" / "candidate_annotations.jsonl",
    "gold_evidence": PROJECT_ROOT / "data" / "gold" / "gold_evidence.jsonl",
    "hard_gold": PROJECT_ROOT / "data" / "output" / "v2" / "hard_filtering_gold.jsonl",
    "hard_extracted": PROJECT_ROOT / "data" / "output" / "v2" / "hard_filtering_extracted.jsonl",
    "soft_gold": PROJECT_ROOT / "data" / "output" / "v2" / "soft_reranking_gold.jsonl",
    "soft_extracted": PROJECT_ROOT / "data" / "output" / "v2" / "soft_reranking_extracted.jsonl",
    "ranking_metrics": PROJECT_ROOT / "data" / "output" / "v2" / "evaluation_rq1b" / "ranking_metrics.json",
    "per_query_metrics": PROJECT_ROOT / "data" / "output" / "v2" / "evaluation_rq1b" / "per_query_metrics.jsonl",
    "hard_diagnostics": PROJECT_ROOT / "data" / "output" / "v2" / "evaluation_rq1b" / "hard_diagnostics.json",
    "soft_diagnostics": PROJECT_ROOT / "data" / "output" / "v2" / "evaluation_rq1b" / "soft_diagnostics.json",
    "rq1b_manifest": PROJECT_ROOT / "data" / "output" / "v2" / "rq1b_run_manifest.json",
}

METRICS = ("rr", "ndcg_at_5", "hit_at_1", "hit_at_5", "recall_at_5")
PRIMARY_COMPARISONS = (
    ("hard_gold", "hard_extracted", "hard_gold_to_extracted"),
    ("soft_gold", "soft_extracted", "soft_gold_to_extracted"),
)
SECONDARY_COMPARISONS = (
    ("hard_extracted", "soft_extracted", "hard_vs_soft_extracted"),
    ("bm25", "hard_extracted", "bm25_vs_hard_extracted"),
    ("bm25", "soft_extracted", "bm25_vs_soft_extracted"),
)


def _read_json(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8") as handle:
        value = json.load(handle)
    if not isinstance(value, dict):
        raise ValueError(f"Expected JSON object: {path}")
    return value


def _read_jsonl(path: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    with path.open("r", encoding="utf-8") as handle:
        for line_number, line in enumerate(handle, 1):
            if not line.strip():
                continue
            try:
                row = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(f"Invalid JSONL at {path}:{line_number}: {exc}") from exc
            if not isinstance(row, dict):
                raise ValueError(f"Expected object at {path}:{line_number}")
            rows.append(row)
    return rows


def _write_json(path: Path, value: Any) -> None:
    with path.open("w", encoding="utf-8", newline="\n") as handle:
        handle.write(json.dumps(value, ensure_ascii=False, indent=2) + "\n")


def _write_jsonl(path: Path, rows: Iterable[Mapping[str, Any]]) -> None:
    with path.open("w", encoding="utf-8", newline="\n") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n")


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _keyed(rows: Iterable[dict[str, Any]], key: str, source: str) -> dict[str, dict[str, Any]]:
    result: dict[str, dict[str, Any]] = {}
    for row in rows:
        identifier = row.get(key)
        if not isinstance(identifier, str) or not identifier:
            raise ValueError(f"Missing {key} in {source}")
        if identifier in result:
            raise ValueError(f"Duplicate {key}={identifier} in {source}")
        result[identifier] = row
    return result


def _fold(text: str) -> str:
    decomposed = unicodedata.normalize("NFD", text.casefold()).replace("đ", "d")
    plain = "".join(char for char in decomposed if not unicodedata.combining(char))
    return " ".join(plain.split())


def _period_keys(periods: Any, *, reporting: bool = False) -> list[list[str]]:
    values = periods if isinstance(periods, list) else [periods]
    keys = {key for value in values if (key := period_key(value, reporting=reporting)) is not None}
    return [list(key) for key in sorted(keys)]


def _semantic_difference_fields(gold: Mapping[str, Any], extracted: Mapping[str, Any]) -> list[str]:
    gold_norm = normalize_provenance(gold)
    extracted_norm = normalize_provenance(extracted)
    differences: list[str] = []
    for field in PROVENANCE_FIELDS:
        if field == "evidence_periods":
            left = _period_keys(gold_norm[field])
            right = _period_keys(extracted_norm[field])
            if left != right:
                differences.append(field)
        elif field == "reporting_period":
            if period_key(gold_norm[field], reporting=True) != period_key(extracted_norm[field], reporting=True):
                differences.append(field)
        elif gold_norm[field] != extracted_norm[field]:
            differences.append(field)
    return differences


def _rank_lookup(rows: Sequence[dict[str, Any]], rank_field: str) -> dict[str, dict[str, int]]:
    result: dict[str, dict[str, int]] = {}
    for row in rows:
        query_id = str(row["query_id"])
        ranking = row.get("ranking") or []
        result[query_id] = {str(item["chunk_id"]): int(item[rank_field]) for item in ranking}
    return result


def _field_match_lookup(rows: Sequence[dict[str, Any]]) -> dict[tuple[str, str], dict[str, float]]:
    result: dict[tuple[str, str], dict[str, float]] = {}
    for row in rows:
        query_id = str(row["query_id"])
        for collection in (row.get("ranking") or [], row.get("filtered_candidates") or []):
            for item in collection:
                result[(query_id, str(item["chunk_id"]))] = {
                    str(field): float(score) for field, score in (item.get("field_matches") or {}).items()
                }
    return result


def _same_page_candidates(unique_candidates: Mapping[str, dict[str, Any]]) -> dict[tuple[str, int], list[dict[str, Any]]]:
    pages: dict[tuple[str, int], list[dict[str, Any]]] = {}
    for candidate in unique_candidates.values():
        location = candidate.get("source_location") or {}
        page = location.get("page")
        if isinstance(page, int):
            pages.setdefault((str(candidate.get("document_id")), page), []).append(candidate)
    return pages


def _diagnose_failure_mechanisms(
    candidate: Mapping[str, Any],
    gold: Mapping[str, Any],
    extracted: Mapping[str, Any],
    difference_fields: Sequence[str],
    same_page: Sequence[Mapping[str, Any]],
    annotation_note: str,
) -> list[dict[str, Any]]:
    """Return conservative post-hoc mechanism labels with explicit evidence levels."""
    items: list[dict[str, Any]] = []
    text = str(candidate.get("text") or "")
    folded = _fold(text)
    gold_norm = normalize_provenance(gold)
    extracted_norm = normalize_provenance(extracted)

    if "statement_type" in difference_fields:
        if (gold_norm["statement_type"] == "REVIEW_REPORT"
                and extracted_norm["statement_type"] in {"BALANCE_SHEET", "INCOME_STATEMENT"}
                and ("ket luan cua kiem toan vien" in folded or "soat xet" in folded)):
            items.append({
                "field": "statement_type",
                "label": "STATEMENT_SECTION_CARRY_OVER",
                "status": "SUPPORTED_BY_TEXT_AND_CODE",
                "implementation_evidence": [
                    "heading_parser recognizes REVIEW_REPORT from BAO CAO SOAT XET but not the continuation heading Kết luận của kiểm toán viên",
                    "The current chunking pipeline reproduces statement-type carry-over across pages when no recognized heading is found",
                ],
            })
        else:
            items.append({
                "field": "statement_type",
                "label": "STATEMENT_TYPE_MISCLASSIFICATION",
                "status": "HYPOTHESIZED",
                "implementation_evidence": ["Gold and machine statement_type differ in the frozen candidate"],
            })

    if "evidence_periods" not in difference_fields:
        return items

    gold_keys = {tuple(key) for key in _period_keys(gold_norm["evidence_periods"])}
    extracted_keys = {tuple(key) for key in _period_keys(extracted_norm["evidence_periods"])}
    missing = gold_keys - extracted_keys
    candidates = list(extract_period_candidates(text)) if candidate.get("chunk_type") == "text" else []
    unknown_dates = [item for item in candidates if item.rejection_reason == "UNKNOWN_ROLE"]
    regulation_dates = [item for item in candidates if item.rejection_reason == "REGULATION_CONTEXT"]
    previous_period_missing = any(
        len(key) >= 2 and any(year in "|".join(key) for year in ("2024", "2025"))
        for key in missing
    ) and ("cung ky" in folded or "nam truoc" in folded)
    if previous_period_missing:
        items.append({
            "field": "evidence_periods",
            "label": "COMPARATIVE_PERIOD_NOT_PROPAGATED",
            "status": "SUPPORTED_BY_TEXT_AND_CODE",
            "implementation_evidence": [
                "Text expresses a same-period/prior-year comparison but the extracted period list omits at least one Gold comparative period",
                "The current period parser does not derive an omitted comparative interval solely from same-period wording",
            ],
        })

    review_period_phrases = (
        "giai doan ba thang ket thuc",
        "giai doan sau thang ket thuc",
        "giai doan sau thang ket thuc",
        "quy ii va giai doan sau thang",
        "quy ii va giai doan sau thang",
    )
    gold_has_range = any(key and key[0] == "RANGE" for key in gold_keys)
    extracted_has_range = any(key and key[0] == "RANGE" for key in extracted_keys)
    if (gold_norm["statement_type"] == "REVIEW_REPORT" and gold_has_range
            and not extracted_has_range and any(phrase in folded for phrase in review_period_phrases)):
        items.append({
            "field": "evidence_periods",
            "label": "COMPOSITE_TEMPORAL_PHRASE_NOT_PARSED",
            "status": "SUPPORTED_BY_TEXT_AND_CODE",
            "implementation_evidence": [
                "Review-report text explicitly describes quarter/half-year periods ending on the stated date",
                "Current paragraph parser retains the explicit point date but does not resolve the same-day period phrase into all Gold ranges",
            ],
        })

    if unknown_dates:
        items.append({
            "field": "evidence_periods",
            "label": "DATE_ROLE_MISCLASSIFICATION",
            "status": "CONFIRMED_CURRENT_IMPLEMENTATION",
            "implementation_evidence": [
                f"Current parser reproduces {len(unknown_dates)} rejected date mention(s) with UNKNOWN_ROLE",
                "extract_evidence_periods excludes roles outside TABLE_PERIOD, EVIDENCE_PERIOD and COMPARATIVE_PERIOD",
            ],
        })
    elif regulation_dates:
        items.append({
            "field": "evidence_periods",
            "label": "DATE_ROLE_MISCLASSIFICATION",
            "status": "CONFIRMED_CURRENT_IMPLEMENTATION",
            "implementation_evidence": [
                f"Current parser reproduces {len(regulation_dates)} rejected date mention(s) as REGULATION_DATE",
            ],
        })

    sibling_has_period_context = any(
        (other.get("context") or {}).get("evidence_periods")
        for other in same_page if other.get("chunk_id") != candidate.get("chunk_id")
    )
    sibling_has_temporal_header = any(
        token in _fold(str(other.get("text") or ""))
        for other in same_page
        for token in ("giai doan ba thang ket thuc", "giai doan sau thang ket thuc")
    )
    if not extracted_keys and gold_keys and not candidates and (sibling_has_period_context or sibling_has_temporal_header):
        items.append({
            "field": "evidence_periods",
            "label": "HEADER_CONTEXT_NOT_PROPAGATED",
            "status": "CONFIRMED_CURRENT_IMPLEMENTATION",
            "implementation_evidence": [
                "The Gold chunk contains no locally recognized date while a same-page sibling contains temporal header/context",
                "The current text_chunker extracts periods independently from each chunk content and does not propagate sibling header periods",
            ],
        })

    if candidate.get("chunk_type") == "table_row" and missing:
        extracted_types = {key[0] for key in extracted_keys}
        gold_types = {key[0] for key in gold_keys}
        range_ends = {key[2] for key in gold_keys if len(key) == 3 and key[0] == "RANGE"}
        point_dates = {key[1] for key in extracted_keys if len(key) == 2 and key[0] == "POINT_IN_TIME"}
        years_to_ranges = extracted_types == {"YEAR"} and gold_types == {"RANGE"}
        points_to_ranges = bool(point_dates) and point_dates <= range_ends and gold_types == {"RANGE"}
        if years_to_ranges:
            label = "MULTIROW_HEADER_FLATTENING"
            status = "SUPPORTED_BY_TEXT_AND_CODE"
            evidence = [
                "Frozen row contains repeated year-only columns while Gold identifies quarter and/or cumulative ranges",
                "The frozen row representation lacks the parent multi-row-header semantics; the current implementation reproduces the resulting year-only representation",
            ]
        elif points_to_ranges:
            label = "TEMPORAL_TYPE_MISCLASSIFICATION"
            status = "SUPPORTED_BY_TEXT_AND_CODE"
            evidence = [
                "Machine context represents statement-period column endpoints as POINT_IN_TIME",
                "Gold and statement semantics identify the same endpoints as period-ending RANGE values",
            ]
        else:
            label = "TABLE_HEADER_PERIOD_EXTRACTION_GAP"
            status = "HYPOTHESIZED"
            evidence = [
                "Frozen structured table context does not cover all Gold period keys",
                "Historical table-parser trace is not available; the exact generation-time branch is not proven",
            ]
        items.append({
            "field": "evidence_periods",
            "label": label,
            "status": status,
            "implementation_evidence": evidence + ([f"Existing annotation note: {annotation_note}"] if annotation_note else []),
        })

    if not any(item["field"] == "evidence_periods" for item in items):
        label = "MISSING_TEMPORAL_EXTRACTION" if not extracted_keys else "PARTIAL_TEMPORAL_EXTRACTION"
        items.append({
            "field": "evidence_periods",
            "label": label,
            "status": "HYPOTHESIZED",
            "implementation_evidence": ["Observed Gold–Extracted period-key difference; the historical generation-time cause could not be fully established"],
        })
    return items


def _mechanism_status(items: Sequence[Mapping[str, Any]]) -> str:
    if not items:
        return "NOT_APPLICABLE"
    statuses = {str(item["status"]) for item in items}
    established = {"CONFIRMED_CURRENT_IMPLEMENTATION", "SUPPORTED_BY_TEXT_AND_CODE"}
    if statuses <= established:
        return "ESTABLISHED_FOR_CURRENT_IMPLEMENTATION"
    if statuses & established:
        return "PARTIALLY_ESTABLISHED"
    if statuses == {"HYPOTHESIZED"}:
        return "HYPOTHESIZED"
    return "UNKNOWN"


def _mean_difference(left: Sequence[float], right: Sequence[float]) -> float:
    return fmean(a - b for a, b in zip(left, right, strict=True))


def _percentile(sorted_values: Sequence[float], proportion: float) -> float:
    if not sorted_values:
        raise ValueError("Cannot compute percentile of empty values")
    position = (len(sorted_values) - 1) * proportion
    lower = math.floor(position)
    upper = math.ceil(position)
    if lower == upper:
        return sorted_values[lower]
    weight = position - lower
    return sorted_values[lower] * (1.0 - weight) + sorted_values[upper] * weight


def _bootstrap_ci(differences: Sequence[float], seed: int) -> tuple[float, float]:
    rng = random.Random(seed)
    size = len(differences)
    samples = sorted(
        fmean(differences[rng.randrange(size)] for _ in range(size))
        for _ in range(RESAMPLES)
    )
    return _percentile(samples, 0.025), _percentile(samples, 0.975)


def _permutation_pvalue(differences: Sequence[float], seed: int) -> float:
    observed = abs(fmean(differences))
    if observed == 0.0:
        return 1.0
    rng = random.Random(seed)
    extreme = 0
    for _ in range(RESAMPLES):
        statistic = abs(fmean(value if rng.getrandbits(1) else -value for value in differences))
        if statistic >= observed - 1e-15:
            extreme += 1
    return (extreme + 1) / (RESAMPLES + 1)


def _exact_mcnemar(left: Sequence[float], right: Sequence[float]) -> tuple[float, int, int]:
    left_only = sum(int(a == 1.0 and b == 0.0) for a, b in zip(left, right, strict=True))
    right_only = sum(int(a == 0.0 and b == 1.0) for a, b in zip(left, right, strict=True))
    discordant = left_only + right_only
    if discordant == 0:
        return 1.0, left_only, right_only
    tail = sum(math.comb(discordant, index) for index in range(min(left_only, right_only) + 1)) / (2 ** discordant)
    return min(1.0, 2.0 * tail), left_only, right_only


def _stable_seed(label: str) -> int:
    return RANDOM_SEED + int(hashlib.sha256(label.encode("utf-8")).hexdigest()[:8], 16)


def _holm_adjust(records: list[dict[str, Any]]) -> None:
    ordered = sorted(enumerate(records), key=lambda item: float(item[1]["p_value_raw"]))
    running = 0.0
    total = len(records)
    for position, (original_index, row) in enumerate(ordered):
        adjusted = min(1.0, (total - position) * float(row["p_value_raw"]))
        running = max(running, adjusted)
        records[original_index]["p_value_holm"] = round(running, 12)
        records[original_index]["significant_after_holm_0_05"] = running < ALPHA


def _statistical_tests(per_query_rows: Sequence[dict[str, Any]]) -> dict[str, Any]:
    lookup = {(str(row["method"]), str(row["query_id"])): row for row in per_query_rows}
    query_ids = sorted({
        str(row["query_id"]) for row in per_query_rows
        if row.get("method") == "bm25" and row.get("candidate_answerable") is True
    })
    if len(query_ids) != 65:
        raise ValueError(f"Expected 65 candidate-answerable queries, found {len(query_ids)}")

    families: dict[str, list[dict[str, Any]]] = {"primary": [], "secondary": []}
    for family, comparisons in (("primary", PRIMARY_COMPARISONS), ("secondary", SECONDARY_COMPARISONS)):
        for method_a, method_b, comparison in comparisons:
            for metric in METRICS:
                left = [float(lookup[(method_a, query_id)][metric]) for query_id in query_ids]
                right = [float(lookup[(method_b, query_id)][metric]) for query_id in query_ids]
                differences = [a - b for a, b in zip(left, right, strict=True)]
                seed = _stable_seed(f"{comparison}:{metric}")
                low, high = _bootstrap_ci(differences, seed)
                row: dict[str, Any] = {
                    "family": family,
                    "comparison": comparison,
                    "method_a": method_a,
                    "method_b": method_b,
                    "metric": metric,
                    "n_queries": len(query_ids),
                    "mean_method_a": round(fmean(left), 12),
                    "mean_method_b": round(fmean(right), 12),
                    "mean_paired_difference_a_minus_b": round(fmean(differences), 12),
                    "unadjusted_paired_bootstrap_95_ci_mean_difference": [round(low, 12), round(high, 12)],
                    "bootstrap_resamples": RESAMPLES,
                }
                if metric in {"hit_at_1", "hit_at_5"}:
                    p_value, left_only, right_only = _exact_mcnemar(left, right)
                    row.update({
                        "test": "EXACT_MCNEMAR_TWO_SIDED",
                        "discordant_a_1_b_0": left_only,
                        "discordant_a_0_b_1": right_only,
                        "p_value_raw": round(p_value, 12),
                    })
                else:
                    row.update({
                        "test": "MONTE_CARLO_PAIRED_PERMUTATION_TWO_SIDED",
                        "permutation_resamples": RESAMPLES,
                        "random_seed": seed,
                        "p_value_raw": round(_permutation_pvalue(differences, seed), 12),
                    })
                families[family].append(row)
        _holm_adjust(families[family])
    return {
        "analysis_view": "candidate_conditional",
        "candidate_answerable_queries": len(query_ids),
        "query_ids": query_ids,
        "difference_convention": "method_a - method_b",
        "alpha": ALPHA,
        "analysis_design": "Primary and secondary comparison families were defined for this post-hoc analysis.",
        "bootstrap_interval_policy": (
            "Unadjusted 95% paired bootstrap confidence intervals are reported for the mean paired difference."
        ),
        "multiple_comparison_policy": "Holm correction was applied separately within each family.",
        "significance_policy": (
            "Statistical significance is determined using Holm-adjusted p-values within each comparison family."
        ),
        "primary_family": families["primary"],
        "secondary_family": families["secondary"],
        "interpretation_limits": [
            "Statistical significance does not imply practical importance or external generalizability.",
            "Tests apply to the fixed 65-query candidate-conditional subset of this benchmark.",
            "The primary family evaluates Gold-to-Extracted degradation; cross-method and BM25 comparisons are secondary.",
        ],
    }


def _git_value(*args: str) -> str:
    result = subprocess.run(
        ["git", *args], cwd=PROJECT_ROOT, text=True, encoding="utf-8",
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False,
    )
    return result.stdout.strip() if result.returncode == 0 else "UNKNOWN"


def build_analysis(output_dir: Path) -> dict[str, Any]:
    missing = [str(path) for path in INPUT_PATHS.values() if not path.is_file()]
    if missing:
        raise FileNotFoundError("Missing RQ1b input(s): " + ", ".join(missing))
    if output_dir.exists():
        raise FileExistsError(f"Refusing to overwrite existing error-analysis artifact: {output_dir}")

    input_hashes_before = {name: _sha256(path) for name, path in INPUT_PATHS.items()}
    git_head_at_generation = _git_value("rev-parse", "HEAD")
    output_relative = str(output_dir.relative_to(PROJECT_ROOT)).replace("\\", "/") + "/"
    git_status_at_generation = [
        line
        for line in _git_value("status", "--short").splitlines()
        if output_relative not in line.replace("\\", "/")
    ]
    queries = _read_jsonl(INPUT_PATHS["queries"])
    pool = _read_jsonl(INPUT_PATHS["pool"])
    provenance_rows = _read_jsonl(INPUT_PATHS["candidate_provenance"])
    annotations = _read_jsonl(INPUT_PATHS["candidate_annotations"])
    gold_evidence_rows = _read_jsonl(INPUT_PATHS["gold_evidence"])
    per_query_rows = _read_jsonl(INPUT_PATHS["per_query_metrics"])
    hard_gold_rows = _read_jsonl(INPUT_PATHS["hard_gold"])
    hard_extracted_rows = _read_jsonl(INPUT_PATHS["hard_extracted"])
    soft_gold_rows = _read_jsonl(INPUT_PATHS["soft_gold"])
    soft_extracted_rows = _read_jsonl(INPUT_PATHS["soft_extracted"])
    hard_diagnostics = _read_json(INPUT_PATHS["hard_diagnostics"])
    ranking_metrics = _read_json(INPUT_PATHS["ranking_metrics"])

    query_by_id = _keyed(queries, "query_id", "queries")
    pool_by_id = _keyed(pool, "query_id", "pool")
    provenance_by_chunk = _keyed(provenance_rows, "chunk_id", "candidate provenance")
    gold_by_query = {str(row["query_id"]): list(row.get("gold_evidence") or []) for row in gold_evidence_rows}
    annotation_by_pair = {(str(row["query_id"]), str(row["chunk_id"])): row for row in annotations}
    unique_candidates: dict[str, dict[str, Any]] = {}
    query_specific_candidate_fields = {"rank", "lexical_score", "base_score"}
    for query_row in pool:
        for candidate in query_row.get("candidates") or []:
            chunk_id = str(candidate["chunk_id"])
            if chunk_id in unique_candidates:
                previous_intrinsic = {
                    key: value for key, value in unique_candidates[chunk_id].items()
                    if key not in query_specific_candidate_fields
                }
                current_intrinsic = {
                    key: value for key, value in candidate.items()
                    if key not in query_specific_candidate_fields
                }
                if previous_intrinsic != current_intrinsic:
                    raise ValueError(f"Conflicting intrinsic candidate snapshots for chunk_id={chunk_id}")
            else:
                unique_candidates[chunk_id] = candidate
    if (len(query_by_id), len(pool_by_id), len(unique_candidates), len(annotations)) != (87, 87, 841, 2610):
        raise ValueError("Unexpected benchmark counts; refusing to freeze analysis")
    if set(unique_candidates) != set(provenance_by_chunk):
        raise ValueError("Candidate provenance does not exactly cover frozen unique chunks")
    if any(row.get("annotation_status") != "ANNOTATED" for row in provenance_rows):
        raise ValueError("All frozen candidate provenance records must be ANNOTATED")

    bm25_ranks = {
        query_id: {str(item["chunk_id"]): int(item["rank"]) for item in row["candidates"]}
        for query_id, row in pool_by_id.items()
    }
    hard_gold_ranks = _rank_lookup(hard_gold_rows, "final_rank")
    hard_extracted_ranks = _rank_lookup(hard_extracted_rows, "final_rank")
    soft_gold_ranks = _rank_lookup(soft_gold_rows, "final_rank")
    soft_extracted_ranks = _rank_lookup(soft_extracted_rows, "final_rank")
    hard_extracted_matches = _field_match_lookup(hard_extracted_rows)
    soft_gold_lookup = _keyed(soft_gold_rows, "query_id", "soft Gold")
    soft_extracted_lookup = _keyed(soft_extracted_rows, "query_id", "soft Extracted")
    soft_gold_items = {
        (query_id, str(item["chunk_id"])): item
        for query_id, row in soft_gold_lookup.items() for item in row["ranking"]
    }
    soft_extracted_items = {
        (query_id, str(item["chunk_id"])): item
        for query_id, row in soft_extracted_lookup.items() for item in row["ranking"]
    }
    pages = _same_page_candidates(unique_candidates)

    per_query_lookup = {(str(row["method"]), str(row["query_id"])): row for row in per_query_rows}
    answerable_query_ids = sorted({
        str(row["query_id"]) for row in per_query_rows
        if row.get("method") == "bm25" and row.get("candidate_answerable") is True
    })
    all_gold_lost_queries = {
        query_id for query_id in answerable_query_ids
        if per_query_lookup[("hard_extracted", query_id)].get("best_gold_rank") is None
    }
    filtered_gold_audit = hard_diagnostics["hard_extracted"]["filtered_gold_audit"]
    priority_chunk_ids = {
        str(row["chunk_id"]) for row in filtered_gold_audit
        if str(row["query_id"]) in all_gold_lost_queries
    }

    chunk_rows: list[dict[str, Any]] = []
    chunk_analysis: dict[str, dict[str, Any]] = {}
    for chunk_id, candidate in unique_candidates.items():
        provenance_row = provenance_by_chunk[chunk_id]
        gold = provenance_row["gold_provenance"]
        extracted = build_extracted_candidate_provenance(candidate)
        gold_norm = normalize_provenance(gold)
        extracted_norm = normalize_provenance(extracted)
        differences = _semantic_difference_fields(gold, extracted)
        location = candidate.get("source_location") or {}
        same_page = pages.get((str(candidate.get("document_id")), location.get("page")), [])
        note = str(provenance_row.get("annotation_note") or "")
        mechanism_items = _diagnose_failure_mechanisms(candidate, gold, extracted, differences, same_page, note)
        pdf_verified = "verified against pdf" in note.casefold()
        verification_sources = ["FROZEN_CHUNK", "CURRENT_CODE_TRACE"] if mechanism_items else ["FROZEN_CHUNK"]
        if pdf_verified:
            verification_sources.append("EXISTING_PDF_VERIFICATION_NOTE")
        mechanism_status = _mechanism_status(mechanism_items)
        priority = chunk_id in priority_chunk_ids
        if not priority:
            review_status = "NOT_PRIORITY_REVIEW_SET"
        elif pdf_verified or mechanism_status == "ESTABLISHED_FOR_CURRENT_IMPLEMENTATION":
            review_status = "REVIEWED_EXISTING_EVIDENCE"
        else:
            review_status = "TARGETED_HUMAN_REVIEW_RECOMMENDED"
        row = {
            "chunk_id": chunk_id,
            "document_id": candidate.get("document_id"),
            "source_file": candidate.get("source_file"),
            "page": location.get("page"),
            "chunk_type": candidate.get("chunk_type"),
            "appears_in_queries": provenance_row.get("appears_in_queries") or [],
            "gold_provenance": gold,
            "extracted_provenance": extracted,
            "normalized_gold_provenance": gold_norm,
            "normalized_extracted_provenance": extracted_norm,
            "gold_evidence_period_keys": _period_keys(gold_norm["evidence_periods"]),
            "extracted_evidence_period_keys": _period_keys(extracted_norm["evidence_periods"]),
            "difference_fields": differences,
            "has_semantic_mismatch": bool(differences),
            "mechanism_status": mechanism_status,
            "mechanism_items": mechanism_items,
            "verification_source": verification_sources,
            "pdf_verified": pdf_verified,
            "priority_all_gold_lost_review": priority,
            "review_status": review_status,
            "historical_generation_cause_confirmed": False,
        }
        chunk_rows.append(row)
        chunk_analysis[chunk_id] = row

    gold_pair_rows: list[dict[str, Any]] = []
    for query_id in sorted(gold_by_query):
        query = query_by_id[query_id]
        required_fields = list(query["required_fields"])
        query_gold = query["gold_query_provenance"]
        for chunk_id in gold_by_query[query_id]:
            if chunk_id not in bm25_ranks[query_id]:
                continue
            analysis = chunk_analysis[chunk_id]
            extracted = analysis["extracted_provenance"]
            field_matches = compute_field_matches(query_gold, extracted, required_fields)
            failed_fields = [field for field, value in field_matches.items() if value < 1.0]
            pair = (query_id, chunk_id)
            gold_pair_rows.append({
                "query_id": query_id,
                "chunk_id": chunk_id,
                "required_fields": required_fields,
                "gold_candidate_provenance": analysis["gold_provenance"],
                "extracted_candidate_provenance": extracted,
                "candidate_difference_fields": analysis["difference_fields"],
                "extracted_field_matches": field_matches,
                "hard_extracted_failed_fields": failed_fields,
                "hard_extracted_decision": "KEPT" if chunk_id in hard_extracted_ranks[query_id] else "FILTERED",
                "bm25_rank": bm25_ranks[query_id][chunk_id],
                "hard_gold_rank": hard_gold_ranks[query_id].get(chunk_id),
                "hard_extracted_rank": hard_extracted_ranks[query_id].get(chunk_id),
                "soft_gold_rank": soft_gold_ranks[query_id].get(chunk_id),
                "soft_extracted_rank": soft_extracted_ranks[query_id].get(chunk_id),
                "soft_gold_provenance_score": soft_gold_items[pair]["provenance_score"],
                "soft_extracted_provenance_score": soft_extracted_items[pair]["provenance_score"],
                "soft_gold_to_extracted_rank_degradation": soft_extracted_ranks[query_id][chunk_id] - soft_gold_ranks[query_id][chunk_id],
                "query_lost_all_gold_under_hard_extracted": query_id in all_gold_lost_queries,
                "ranking_consequence": {
                    "hard_gold_survived": chunk_id in hard_gold_ranks[query_id],
                    "hard_extracted_survived": chunk_id in hard_extracted_ranks[query_id],
                    "soft_extracted_hit_at_5": soft_extracted_ranks[query_id][chunk_id] <= 5,
                },
                "mechanism_status": analysis["mechanism_status"],
                "mechanism_items": analysis["mechanism_items"],
                "verification_source": analysis["verification_source"],
                "pdf_verified": analysis["pdf_verified"],
                "review_status": analysis["review_status"],
            })
    if len(gold_pair_rows) != 97:
        raise ValueError(f"Expected 97 Gold pairs in the frozen pool, found {len(gold_pair_rows)}")

    transition_rows: list[dict[str, Any]] = []
    for query_id in answerable_query_ids:
        method_metrics = {
            method: {metric: per_query_lookup[(method, query_id)][metric] for metric in METRICS}
            | {
                "best_gold_rank": per_query_lookup[(method, query_id)]["best_gold_rank"],
                "gold_ranks": per_query_lookup[(method, query_id)]["gold_ranks"],
                "ranking_size": per_query_lookup[(method, query_id)]["ranking_size"],
            }
            for method in ("bm25", "hard_gold", "hard_extracted", "soft_gold", "soft_extracted")
        }
        lost_chunks = [
            chunk_id for chunk_id in gold_by_query[query_id]
            if chunk_id in bm25_ranks[query_id] and chunk_id not in hard_extracted_ranks[query_id]
        ]
        transition_rows.append({
            "query_id": query_id,
            "gold_count_in_frozen_pool": per_query_lookup[("bm25", query_id)]["gold_count"],
            "method_metrics": method_metrics,
            "hard_gold_to_extracted": {
                "hit_at_1": f"{int(method_metrics['hard_gold']['hit_at_1'])}->{int(method_metrics['hard_extracted']['hit_at_1'])}",
                "hit_at_5": f"{int(method_metrics['hard_gold']['hit_at_5'])}->{int(method_metrics['hard_extracted']['hit_at_5'])}",
                "rr_change_extracted_minus_gold": round(method_metrics["hard_extracted"]["rr"] - method_metrics["hard_gold"]["rr"], 12),
            },
            "soft_gold_to_extracted": {
                "hit_at_1": f"{int(method_metrics['soft_gold']['hit_at_1'])}->{int(method_metrics['soft_extracted']['hit_at_1'])}",
                "hit_at_5": f"{int(method_metrics['soft_gold']['hit_at_5'])}->{int(method_metrics['soft_extracted']['hit_at_5'])}",
                "rr_change_extracted_minus_gold": round(method_metrics["soft_extracted"]["rr"] - method_metrics["soft_gold"]["rr"], 12),
            },
            "hard_extracted_filtered_gold_chunk_ids": lost_chunks,
            "hard_extracted_lost_all_gold": query_id in all_gold_lost_queries,
        })

    pair_by_id = {(row["query_id"], row["chunk_id"]): row for row in gold_pair_rows}
    representative_specs = [
        ("Q069", "VNM_Baocaotaichinh_Q1_2025_Soatxet_Congtyme_p0012_text_002", "HEADER_CONTEXT_LOSS_PDF_VERIFIED"),
        ("Q080", "VNM_Baocaotaichinh_Q2_2025_Soatxet_Hopnhat_p0014_text_002", "HEADER_CONTEXT_LOSS_PDF_VERIFIED"),
        ("Q073", "VNM_Baocaotaichinh_Q1_2025_Soatxet_Congtyme_p0006_text_001", "STATEMENT_AND_TEMPORAL_MISMATCH"),
        ("Q044", "FPT_Baocaotaichinh_Q2_2026_Congtyme_p0007_text_002", "COMPARATIVE_PERIOD_LOSS"),
        ("Q047", "FPT_Baocaotaichinh_Q2_2026_Congtyme_p0015_text_002", "DATE_ROLE_REJECTION"),
        ("Q033", "FPT_Baocaotaichinh_Q1_2026_Hopnhat_p0032_text_002", "TEXT_TEMPORAL_LOSS_WITH_TABLE_FALLBACK"),
        ("Q001", "FPT_Baocaotaichinh_Q1_2026_Hopnhat_p0003_table_012", "STABLE_POSITIVE_CONTROL"),
    ]
    representative_rows = []
    for query_id, chunk_id, role in representative_specs:
        row = dict(pair_by_id[(query_id, chunk_id)])
        row["case_role"] = role
        row["relevance"] = 1
        representative_rows.append(row)
    negative_pair = ("Q001", "FPT_Baocaotaichinh_Q1_2026_Hopnhat_p0003_table_013")
    negative_annotation = annotation_by_pair[negative_pair]
    negative_soft = soft_extracted_items[negative_pair]
    representative_rows.append({
        "query_id": negative_pair[0],
        "chunk_id": negative_pair[1],
        "case_role": "PROVENANCE_COMPATIBILITY_NOT_CONTENT_RELEVANCE",
        "relevance": negative_annotation["relevance"],
        "negative_type": negative_annotation["negative_type"],
        "bm25_rank": bm25_ranks[negative_pair[0]][negative_pair[1]],
        "soft_extracted_rank": negative_soft["final_rank"],
        "soft_extracted_provenance_score": negative_soft["provenance_score"],
        "interpretation": "A non-relevant sub-item can have perfect provenance compatibility; provenance does not determine content relevance.",
    })

    statistical_results = _statistical_tests(per_query_rows)
    mismatch_rows = [row for row in chunk_rows if row["has_semantic_mismatch"]]
    mechanism_counts = Counter(
        item["label"] for row in mismatch_rows for item in row["mechanism_items"]
    )
    priority_rows = [row for row in chunk_rows if row["priority_all_gold_lost_review"]]
    priority_status_counts = Counter(row["review_status"] for row in priority_rows)
    summary = {
        "status": "PASS_WITH_TARGETED_REVIEW_REMAINING" if priority_status_counts.get("TARGETED_HUMAN_REVIEW_RECOMMENDED") else "PASS",
        "scope": {
            "total_queries": len(query_by_id),
            "candidate_answerable_queries": len(answerable_query_ids),
            "candidate_miss_queries": ranking_metrics["query_counts"]["candidate_miss_queries"],
            "candidate_pairs": len(annotations),
            "unique_chunks": len(unique_candidates),
            "gold_pairs_in_frozen_pool": len(gold_pair_rows),
        },
        "semantic_mismatch": {
            "comparison_policy": "Normalized scalar fields; evidence periods compared as order-independent semantic period-key sets",
            "unique_chunks_with_any_mismatch": len(mismatch_rows),
            "by_field": dict(sorted(Counter(field for row in mismatch_rows for field in row["difference_fields"]).items())),
            "observed_or_reproduced_mechanism_label_counts_overlapping": dict(sorted(mechanism_counts.items())),
            "historical_generation_cause_fully_established": False,
        },
        "hard_extracted_gold_impact": {
            "gold_pairs": hard_diagnostics["hard_extracted"]["gold_in_frozen_pool"],
            "survived": hard_diagnostics["hard_extracted"]["gold_survived_hard"],
            "filtered": hard_diagnostics["hard_extracted"]["gold_filtered_by_hard"],
            "queries_losing_all_gold": len(all_gold_lost_queries),
            "all_gold_lost_query_ids": sorted(all_gold_lost_queries),
            "priority_filtered_pairs": sum(row["query_id"] in all_gold_lost_queries for row in gold_pair_rows if row["hard_extracted_decision"] == "FILTERED"),
            "priority_unique_chunks": len(priority_chunk_ids),
            "priority_review_status": dict(sorted(priority_status_counts.items())),
        },
        "statistical_testing": {
            "completed": True,
            "view": "candidate_conditional",
            "n_queries": len(answerable_query_ids),
            "primary_test_count": len(statistical_results["primary_family"]),
            "secondary_test_count": len(statistical_results["secondary_family"]),
            "analysis_design": statistical_results["analysis_design"],
            "bootstrap_interval_policy": statistical_results["bootstrap_interval_policy"],
            "correction": statistical_results["multiple_comparison_policy"],
            "significance_policy": statistical_results["significance_policy"],
        },
        "interpretation_constraints": [
            "Mismatch establishes a Gold–Extracted difference, not automatically an OCR error.",
            "Labels describe observed provenance differences or failure mechanisms reproduced with the current implementation. They do not establish the historical generation-time cause.",
            "Without a contemporaneous generation-time trace or log, the historical generation-time cause could not be fully established.",
            "This post-hoc artifact was not used by retrieval, Hard/Soft ranking, or relevance annotation.",
            "Q033 is a temporal-provenance loss case, not a relevance concern or query-level Top-5 failure.",
        ],
    }

    output_dir.parent.mkdir(parents=True, exist_ok=True)
    temp_dir = Path(tempfile.mkdtemp(prefix="rq1b_error_analysis_", dir=output_dir.parent))
    try:
        _write_jsonl(temp_dir / "chunk_provenance_comparison.jsonl", chunk_rows)
        _write_jsonl(temp_dir / "gold_pair_error_audit.jsonl", gold_pair_rows)
        _write_jsonl(temp_dir / "per_query_transitions.jsonl", transition_rows)
        _write_jsonl(temp_dir / "representative_cases.jsonl", representative_rows)
        _write_json(temp_dir / "statistical_tests.json", statistical_results)
        _write_json(temp_dir / "summary.json", summary)
        input_hashes_after = {name: _sha256(path) for name, path in INPUT_PATHS.items()}
        if input_hashes_after != input_hashes_before:
            raise RuntimeError("An input changed while analysis was running; artifact not frozen")
        artifact_files = sorted(path for path in temp_dir.iterdir() if path.is_file())
        manifest = {
            "artifact": "rq1b_error_analysis_v2",
            "created_at": datetime.now(timezone.utc).isoformat(),
            "git_head": git_head_at_generation,
            "git_status_at_generation": git_status_at_generation,
            "generator": str(Path(__file__).resolve().relative_to(PROJECT_ROOT)).replace("\\", "/"),
            "generator_sha256": _sha256(Path(__file__)),
            "random_seed": RANDOM_SEED,
            "statistical_resamples": RESAMPLES,
            "input_sha256": input_hashes_before,
            "output_sha256": {path.name: _sha256(path) for path in artifact_files},
            "safety": {
                "canonical_inputs_modified": False,
                "retrieval_executed": False,
                "hard_soft_executed": False,
                "gold_used_for_ranking": False,
                "analysis_is_post_hoc": True,
            },
        }
        _write_json(temp_dir / "manifest.json", manifest)
        temp_dir.replace(output_dir)
    except Exception:
        shutil.rmtree(temp_dir, ignore_errors=True)
        raise
    return summary


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT_DIR)
    args = parser.parse_args()
    output_dir = args.output_dir.resolve()
    summary = build_analysis(output_dir)
    print("=== RQ1b Error Analysis ===")
    print(f"Output: {output_dir}")
    print(f"Status: {summary['status']}")
    print(f"Unique chunks: {summary['scope']['unique_chunks']}")
    print(f"Semantic mismatches: {summary['semantic_mismatch']['unique_chunks_with_any_mismatch']}")
    print(f"Hard-filtered Gold: {summary['hard_extracted_gold_impact']['filtered']}")
    print(f"All-Gold-lost queries: {summary['hard_extracted_gold_impact']['queries_losing_all_gold']}")
    print(f"Priority unique chunks: {summary['hard_extracted_gold_impact']['priority_unique_chunks']}")
    print("Statistical tests: COMPLETE")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
