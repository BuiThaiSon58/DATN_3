#!/usr/bin/env python3
"""Unified SG-STR runner for RQ1c.

The final ``infer`` phase runs E1/E2 and mandatory C8/C7 safety gates over
every frozen candidate without reading query or Gold data. The ``evaluate``
phase verifies inference hashes before opening Gold provenance.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import re
import subprocess
import time
import unicodedata
from collections import Counter, defaultdict
from copy import deepcopy
from dataclasses import asdict
from difflib import SequenceMatcher
from pathlib import Path
from typing import Any, Iterable


OUT = Path(__file__).resolve().parent


def find_root(start: Path) -> Path:
    for path in (start, *start.parents):
        if (path / "config.py").is_file() and (path / "src").is_dir():
            return path
    raise RuntimeError("Repository root not found")


ROOT = find_root(OUT)

import sys

if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
BENCHMARK_SRC = ROOT / "chunk" / "benchmark" / "src"
if str(BENCHMARK_SRC) not in sys.path:
    sys.path.append(str(BENCHMARK_SRC))

import config as repo_config
from src.parsing.evidence_period_parser import evidence_period_from_label
from src.parsing.layout_parser import OCRLine, group_words_into_lines
from src.parsing.ocr import ocr_page
from src.parsing.period_parser import (
    PeriodHeader,
    detect_period_headers,
    detect_temporal_parent_headers,
)
from src.parsing.table_layout_parser import detect_financial_table
from src.parsing.table_region_detector import _numeric_words
from src.schemas.models import PipelineConfig
from src.utils.provenance_matching import period_key

from src.sgstr.checks.decision import (
    constraint_defaults as constraint_defaults,
    make_final_decision as _make_final_decision,
    self_check_constraints as self_check_constraints,
)
from src.sgstr.checks.hsv import (
    c8_parent_group_coverage,
    parent_signature as parent_signature,
)
from src.sgstr.checks.period_keys import (
    canonical_keys,
    direct_child_range as direct_child_range,
    emitted_period_key as emitted_period_key,
)
from src.sgstr.checks.tcc import (
    c7_child_parent_conflict,
    strong_parent_scope_evidence as strong_parent_scope_evidence,
)


POOL = ROOT / "data/output/rq1/shared/v2/query_candidates_v2.jsonl"
LOCK = ROOT / "data/output/rq1/shared/v2/query_candidates_v2.lock.json"
PDF_DIR = ROOT / "data/pdf"
S5_REFERENCE = OUT.parent / "S5_pdf_verification.csv"

E1_OUTPUT = OUT / "E1_source_localization.jsonl"
E2_OUTPUT = OUT / "E2_header_value_period_alignment.jsonl"
MANIFEST_OUTPUT = OUT / "E1_E2_run_manifest.json"
EVALUATION_OUTPUT = OUT / "E1_E2_posthoc_evaluation.csv"
SUMMARY_OUTPUT = OUT / "E1_E2_summary.json"

DEV_CASES = {
    "A": "FPT_Baocaotaichinh_Q2_2026_Congtyme_p0006_table_005",
    "B": "VNM_Baocaotaichinh_Q2_2025_Soatxet_Hopnhat_p0010_table_008",
    "C": "FPT_Baocaotaichinh_Q2_2026_Congtyme_p0004_table_011",
    "D": "VNM_Baocaotaichinh_Q2_2025_Soatxet_Hopnhat_p0014_table_001",
}

S5_BY_CASE = {"A": "S5-04", "B": "S5-06", "C": "S5-10", "D": "S5-08"}


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    with path.open("r", encoding="utf-8") as stream:
        return [json.loads(line) for line in stream if line.strip()]


def write_json(path: Path, value: Any) -> None:
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def write_jsonl(path: Path, rows: Iterable[dict[str, Any]]) -> None:
    path.write_text(
        "".join(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n" for row in rows),
        encoding="utf-8",
    )


from functools import partial

from src.parsing import period_parser as _historical_period_parser
from src.sgstr.header_alignment import align_header_value_period as _shared_alignment
from src.sgstr.source_row import (
    bbox_dict, fold, locate_source_row, numeric_signature, numeric_similarity, text_similarity,
)

align_header_value_period = partial(_shared_alignment, parser=_historical_period_parser)


def load_candidates() -> dict[str, dict[str, Any]]:
    wanted = set(DEV_CASES.values())
    found: dict[str, dict[str, Any]] = {}
    for row in read_jsonl(POOL):
        # Query-level data is deliberately discarded. Only candidate records enter inference.
        for candidate in row.get("candidates") or []:
            chunk_id = str(candidate.get("chunk_id"))
            if chunk_id in wanted and chunk_id not in found:
                found[chunk_id] = candidate
    missing = wanted - set(found)
    if missing:
        raise RuntimeError(f"Missing development candidates: {sorted(missing)}")
    return found


def git_head() -> str | None:
    try:
        return subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    except Exception:
        return None


def run_development_inference() -> None:
    import pymupdf

    candidates = load_candidates()
    pipeline_config = PipelineConfig(
        ocr_enabled=True,
        ocr_dpi=repo_config.OCR_DPI,
        ocr_languages=repo_config.OCR_LANGUAGES,
        tesseract_cmd=repo_config.TESSERACT_CMD,
        tessdata_dir=str(repo_config.TESSDATA_DIR),
    )
    pages: dict[tuple[str, int], dict[str, Any]] = {}
    e1_rows: list[dict[str, Any]] = []
    e2_rows: list[dict[str, Any]] = []
    started = time.perf_counter()
    for case_id, chunk_id in DEV_CASES.items():
        candidate = candidates[chunk_id]
        source_file = str(candidate.get("source_file"))
        page_number = int((candidate.get("source_location") or {}).get("page"))
        key = (source_file, page_number)
        if key not in pages:
            pdf_path = PDF_DIR / source_file
            with pymupdf.open(pdf_path) as document:
                page = document.load_page(page_number - 1)
                page_started = time.perf_counter()
                result = ocr_page(
                    page,
                    document_id=str(candidate.get("document_id")),
                    page_number=page_number,
                    config=pipeline_config,
                    cache_dir=None,
                ).page_result
                layout = detect_financial_table(
                    result.text,
                    result.words,
                    result.width,
                    page=page_number,
                    page_height=result.height,
                    config=pipeline_config,
                )
                pages[key] = {
                    "result": result,
                    "lines": group_words_into_lines(result.words, pipeline_config.line_y_tolerance_ratio),
                    "layout": layout,
                    "elapsed_ms": round((time.perf_counter() - page_started) * 1000, 3),
                    "pdf_sha256": sha256(pdf_path),
                }
        page_data = pages[key]
        e1 = locate_source_row(candidate, page_data["lines"], page_data["layout"])
        e1_record = {
            "case_id": case_id,
            "chunk_id": chunk_id,
            "source_file": source_file,
            "source_page": page_number,
            "pdf_sha256": page_data["pdf_sha256"],
            "candidate_row_label": (candidate.get("context") or {}).get("row_label"),
            "candidate_values": [value.get("raw_value") for value in (candidate.get("context") or {}).get("values") or []],
            "candidate_bbox": (candidate.get("source_location") or {}).get("bbox"),
            "ocr_page_width": page_data["result"].width,
            "ocr_page_height": page_data["result"].height,
            "ocr_mean_confidence": page_data["result"].mean_confidence,
            "ocr_elapsed_ms_shared_page": page_data["elapsed_ms"],
            **e1,
        }
        e2 = align_header_value_period(candidate, page_data["lines"], page_data["result"].width, e1_record)
        e2_record = {
            "case_id": case_id,
            "chunk_id": chunk_id,
            "source_file": source_file,
            "source_page": page_number,
            "original_evidence_periods": (candidate.get("context") or {}).get("evidence_periods") or [],
            **e2,
        }
        e1_rows.append(e1_record)
        e2_rows.append(e2_record)

    write_jsonl(E1_OUTPUT, e1_rows)
    write_jsonl(E2_OUTPUT, e2_rows)
    manifest = {
        "method_version": "E1_E2_DEV_V1",
        "phase": "INFERENCE_COMPLETE_BEFORE_REFERENCE_ACCESS",
        "development_cases": DEV_CASES,
        "input_policy": "FROZEN_CANDIDATE_PLUS_SOURCE_PDF_ONLY",
        "query_or_gold_used": False,
        "pool": {"path": str(POOL.relative_to(ROOT)), "sha256": sha256(POOL)},
        "lock": {"path": str(LOCK.relative_to(ROOT)), "sha256": sha256(LOCK)},
        "pdf_pages_processed": len(pages),
        "ocr_config": {
            "dpi": pipeline_config.ocr_dpi,
            "languages": list(pipeline_config.ocr_languages),
            "psm": pipeline_config.tesseract_psm,
            "oem": pipeline_config.tesseract_oem,
            "autorotate": pipeline_config.ocr_autorotate,
            "deskew": pipeline_config.ocr_deskew,
            "thresholding": pipeline_config.ocr_thresholding,
        },
        "thresholds": {
            "row_total": 0.80,
            "row_value": 0.75,
            "row_label_or_bbox": [0.70, 0.60],
            "unique_margin": 0.10,
            "child_header_x_tolerance_page_ratio": 0.08,
            "child_search_lines": 8,
            "parent_search_lines": 4,
        },
        "outputs": {
            E1_OUTPUT.name: sha256(E1_OUTPUT),
            E2_OUTPUT.name: sha256(E2_OUTPUT),
        },
        "git_head": git_head(),
        "script_sha256": sha256(Path(__file__).resolve()),
        "config_sha256": sha256(ROOT / "config.py"),
        "elapsed_ms": round((time.perf_counter() - started) * 1000, 3),
    }
    write_json(MANIFEST_OUTPUT, manifest)


def parse_reference_periods(value: str) -> list[tuple[str, ...]]:
    periods = []
    for item in value.split(";"):
        item = item.strip()
        label = re.sub(r"^(?:RANGE|POINT|YEAR)\s+", "", item).strip()
        if not label:
            continue
        period = evidence_period_from_label(label)
        key = period_key(period.to_dict())
        if key is not None:
            periods.append(key)
    return sorted(set(periods))


def run_development_evaluation() -> None:
    if not E1_OUTPUT.is_file() or not E2_OUTPUT.is_file() or not MANIFEST_OUTPUT.is_file():
        raise RuntimeError("Inference outputs must exist before reference evaluation")
    manifest = json.loads(MANIFEST_OUTPUT.read_text(encoding="utf-8"))
    if manifest.get("phase") != "INFERENCE_COMPLETE_BEFORE_REFERENCE_ACCESS":
        raise RuntimeError("Inference/reference separation marker missing")
    if manifest["outputs"].get(E1_OUTPUT.name) != sha256(E1_OUTPUT) or manifest["outputs"].get(E2_OUTPUT.name) != sha256(E2_OUTPUT):
        raise RuntimeError("Inference outputs changed before reference evaluation")

    e1 = {row["case_id"]: row for row in read_jsonl(E1_OUTPUT)}
    e2 = {row["case_id"]: row for row in read_jsonl(E2_OUTPUT)}
    with S5_REFERENCE.open("r", encoding="utf-8", newline="") as stream:
        s5 = {row["case_id"]: row for row in csv.DictReader(stream)}
    rows = []
    for case_id in DEV_CASES:
        reference = s5[S5_BY_CASE[case_id]]
        predicted_keys = sorted(tuple(value) for value in e2[case_id].get("canonical_period_keys") or [])
        expected_keys = parse_reference_periods(reference["source_periods_verified"])
        e1_agreement = bool(
            e1[case_id]["status"] == "PASS"
            and e1[case_id]["source_file"] == reference["source_file"]
            and int(e1[case_id]["source_page"]) == int(reference["page"])
        )
        e2_exact = bool(e2[case_id]["status"] == "PASS" and predicted_keys == expected_keys)
        rows.append({
            "case_id": case_id,
            "chunk_id": DEV_CASES[case_id],
            "reference_case_id": S5_BY_CASE[case_id],
            "reference_status": reference["pdf_verification_status"],
            "e1_status": e1[case_id]["status"],
            "e1_row_localized": e1[case_id]["row_localized"],
            "e1_table_region_localized": e1[case_id]["table_region_localized"],
            "e1_reference_page_agreement": e1_agreement,
            "e2_status": e2[case_id]["status"],
            "e2_failure_reason": e2[case_id].get("failure_reason"),
            "predicted_period_keys": json.dumps(predicted_keys, ensure_ascii=False),
            "reference_period_keys": json.dumps(expected_keys, ensure_ascii=False),
            "e2_exact_period_set_match": e2_exact,
        })
    with EVALUATION_OUTPUT.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    summary = {
        "classification": "DEVELOPMENT_FEASIBILITY_EXPERIMENT",
        "case_count": len(rows),
        "e1_pass": sum(row["e1_status"] == "PASS" for row in rows),
        "e1_reference_page_agreement": sum(row["e1_reference_page_agreement"] for row in rows),
        "e2_pipeline_pass": sum(row["e2_status"] == "PASS" for row in rows),
        "e2_exact_period_set_match": sum(row["e2_exact_period_set_match"] for row in rows),
        "all_e1_pass": all(row["e1_status"] == "PASS" for row in rows),
        "all_e2_exact": all(row["e2_exact_period_set_match"] for row in rows),
        "reference_accessed_only_after_inference_freeze": True,
        "inference_output_hashes": manifest["outputs"],
        "evaluation_output": EVALUATION_OUTPUT.name,
    }
    write_json(SUMMARY_OUTPUT, summary)


# ---------------------------------------------------------------------------
# Unified full-candidate SG-STR implementation (C1-C8)
# ---------------------------------------------------------------------------

GOLD = ROOT / "data/gold/rq1/candidate_provenance.jsonl"
FINAL_SOURCE_EVIDENCE = OUT / "rq1c_source_evidence.jsonl"
FINAL_DECISIONS = OUT / "rq1c_final_decisions.jsonl"
FINAL_MANIFEST = OUT / "rq1c_final_manifest.json"
FINAL_EVALUATION = OUT / "rq1c_final_evaluation.csv"
FINAL_SUMMARY = OUT / "rq1c_final_summary.json"
FINAL_INTEGRITY_PRE = OUT / "rq1c_final_integrity_pre.json"
FINAL_INTEGRITY_POST = OUT / "rq1c_final_integrity_post.json"

def load_unique_candidates() -> tuple[dict[str, dict[str, Any]], int]:
    candidates: dict[str, dict[str, Any]] = {}
    signatures: dict[str, str] = {}
    conflicts = 0
    for query_row in read_jsonl(POOL):
        for candidate in query_row.get("candidates") or []:
            chunk_id = str(candidate.get("chunk_id"))
            relevant = {
                key: candidate.get(key)
                for key in (
                    "chunk_id", "document_id", "source_file", "source_location",
                    "chunk_type", "text", "context", "document_metadata",
                )
            }
            signature = json.dumps(relevant, ensure_ascii=False, sort_keys=True)
            if chunk_id in signatures and signatures[chunk_id] != signature:
                conflicts += 1
            elif chunk_id not in candidates:
                candidates[chunk_id] = candidate
                signatures[chunk_id] = signature
    return candidates, conflicts


def make_final_decision(candidate: dict[str, Any], e1: dict[str, Any] | None,
                        e2: dict[str, Any] | None) -> dict[str, Any]:
    """Keep the legacy entry point and its overridable checks."""
    return _make_final_decision(
        candidate, e1, e2,
        hsv_check=c8_parent_group_coverage,
        tcc_check=c7_child_parent_conflict,
    )


def integrity_snapshot(label: str) -> dict[str, Any]:
    lock = json.loads(LOCK.read_text(encoding="utf-8"))
    pool_hash = sha256(POOL)
    expected = lock.get("pool_sha256") or lock.get("candidate_file_sha256")
    return {
        "classification": "OBSERVED",
        "label": label,
        "pool": {"path": str(POOL.relative_to(ROOT)), "sha256": pool_hash,
                 "expected_lock_sha256": expected, "matches_lock": pool_hash == expected},
        "lock": {"path": str(LOCK.relative_to(ROOT)), "sha256": sha256(LOCK),
                 "state": lock.get("state"), "status": lock.get("status")},
        "integrity_ok": pool_hash == expected,
    }


def extract_source_evidence_from_pdfs(
    candidates: dict[str, dict[str, Any]],
) -> tuple[dict[str, dict[str, Any]], dict[str, dict[str, Any]], list[dict[str, Any]]]:
    import pymupdf

    pipeline_config = PipelineConfig(
        ocr_enabled=True,
        ocr_dpi=repo_config.OCR_DPI,
        ocr_languages=repo_config.OCR_LANGUAGES,
        tesseract_cmd=repo_config.TESSERACT_CMD,
        tessdata_dir=str(repo_config.TESSDATA_DIR),
    )
    grouped: dict[tuple[str, int], list[dict[str, Any]]] = defaultdict(list)
    for candidate in candidates.values():
        if candidate.get("chunk_type") != "table_row":
            continue
        source_file = str(candidate.get("source_file") or "")
        page = (candidate.get("source_location") or {}).get("page")
        if source_file and page is not None:
            grouped[(source_file, int(page))].append(candidate)
    e1_by_id: dict[str, dict[str, Any]] = {}
    e2_by_id: dict[str, dict[str, Any]] = {}
    page_errors = []
    items = sorted(grouped.items())
    for page_index, ((source_file, page_number), page_candidates) in enumerate(items, 1):
        page_started = time.perf_counter()
        pdf_path = PDF_DIR / source_file
        try:
            if not pdf_path.is_file():
                raise FileNotFoundError(str(pdf_path))
            with pymupdf.open(pdf_path) as document:
                page = document.load_page(page_number - 1)
                page_result = ocr_page(
                    page,
                    document_id=str(page_candidates[0].get("document_id")),
                    page_number=page_number,
                    config=pipeline_config,
                    cache_dir=None,
                ).page_result
            lines = group_words_into_lines(
                page_result.words, pipeline_config.line_y_tolerance_ratio
            )
            layout = detect_financial_table(
                page_result.text, page_result.words, page_result.width,
                page=page_number, page_height=page_result.height, config=pipeline_config,
            )
            pdf_hash = sha256(pdf_path)
            elapsed = round((time.perf_counter() - page_started) * 1000, 3)
            for candidate in sorted(page_candidates, key=lambda row: str(row.get("chunk_id"))):
                chunk_id = str(candidate.get("chunk_id"))
                e1 = locate_source_row(candidate, lines, layout)
                e1_record = {
                    "chunk_id": chunk_id,
                    "source_file": source_file,
                    "source_page": page_number,
                    "pdf_sha256": pdf_hash,
                    "candidate_row_label": (candidate.get("context") or {}).get("row_label"),
                    "candidate_values": [
                        value.get("raw_value")
                        for value in (candidate.get("context") or {}).get("values") or []
                    ],
                    "candidate_bbox": (candidate.get("source_location") or {}).get("bbox"),
                    "ocr_page_width": page_result.width,
                    "ocr_page_height": page_result.height,
                    "ocr_mean_confidence": page_result.mean_confidence,
                    "ocr_elapsed_ms_shared_page": elapsed,
                    **e1,
                }
                e2 = align_header_value_period(candidate, lines, page_result.width, e1_record)
                e2_record = {
                    "chunk_id": chunk_id,
                    "source_file": source_file,
                    "source_page": page_number,
                    "original_evidence_periods":
                        (candidate.get("context") or {}).get("evidence_periods") or [],
                    **e2,
                }
                e1_by_id[chunk_id] = e1_record
                e2_by_id[chunk_id] = e2_record
        except Exception as error:
            page_errors.append({
                "source_file": source_file,
                "source_page": page_number,
                "error_type": type(error).__name__,
                "error": str(error),
                "candidate_count": len(page_candidates),
            })
        print(
            f"RQ1C_PAGE {page_index}/{len(items)} {source_file} p{page_number} "
            f"candidates={len(page_candidates)}",
            flush=True,
        )
    return e1_by_id, e2_by_id, page_errors


def run_final_inference() -> None:
    self_check_constraints()
    pre = integrity_snapshot("RQ1C_FINAL_PRE")
    write_json(FINAL_INTEGRITY_PRE, pre)
    if not pre["integrity_ok"]:
        raise RuntimeError("Frozen pool/lock integrity check failed")
    candidates, duplicate_conflicts = load_unique_candidates()
    started = time.perf_counter()
    e1_by_id, e2_by_id, page_errors = extract_source_evidence_from_pdfs(candidates)
    source_mode = "FROZEN_CANDIDATE_PLUS_SOURCE_PDF"

    evidence_rows = []
    decisions = []
    for chunk_id in sorted(candidates):
        candidate = candidates[chunk_id]
        e1 = e1_by_id.get(chunk_id)
        e2 = e2_by_id.get(chunk_id)
        if candidate.get("chunk_type") == "table_row" and e1 is not None and e2 is not None:
            evidence_rows.append({
                "chunk_id": chunk_id,
                "source_file": candidate.get("source_file"),
                "source_page": (candidate.get("source_location") or {}).get("page"),
                "e1": e1,
                "e2": e2,
            })
        decisions.append(make_final_decision(candidate, e1, e2))
    if len(decisions) != 841:
        raise RuntimeError(f"Expected 841 decisions, got {len(decisions)}")
    if len(evidence_rows) != 345:
        raise RuntimeError(f"Expected 345 table evidence rows, got {len(evidence_rows)}")
    write_jsonl(FINAL_SOURCE_EVIDENCE, evidence_rows)
    write_jsonl(FINAL_DECISIONS, decisions)
    counts = Counter(row["decision"] for row in decisions)
    manifest = {
        "method_version": "SG_STR_C1_C8_FINAL_V1",
        "phase": "INFERENCE_COMPLETE_BEFORE_GOLD_ACCESS",
        "input_policy": source_mode,
        "query_or_gold_used": False,
        "constraint_order": ["C1", "C2", "C3", "C4", "C5", "C8", "C7", "C6"],
        "candidate_count": len(decisions),
        "table_candidate_count": len(evidence_rows),
        "duplicate_candidate_content_conflicts": duplicate_conflicts,
        "page_errors": page_errors,
        "decision_counts_pre_gold": {
            key: counts.get(key, 0)
            for key in ("SKIP", "KEEP_VERIFIED", "RECONCILE", "ABSTAIN")
        },
        "pool": {"path": str(POOL.relative_to(ROOT)), "sha256": sha256(POOL)},
        "lock": {"path": str(LOCK.relative_to(ROOT)), "sha256": sha256(LOCK)},
        "outputs": {
            FINAL_SOURCE_EVIDENCE.name: sha256(FINAL_SOURCE_EVIDENCE),
            FINAL_DECISIONS.name: sha256(FINAL_DECISIONS),
        },
        "script_sha256": sha256(Path(__file__).resolve()),
        "git_head": git_head(),
        "elapsed_ms": round((time.perf_counter() - started) * 1000, 3),
    }
    write_json(FINAL_MANIFEST, manifest)


def verify_final_inference() -> dict[str, Any]:
    if not all(path.is_file() for path in (
        FINAL_SOURCE_EVIDENCE, FINAL_DECISIONS, FINAL_MANIFEST
    )):
        raise RuntimeError("Complete final inference outputs are required")
    manifest = json.loads(FINAL_MANIFEST.read_text(encoding="utf-8"))
    if manifest.get("phase") != "INFERENCE_COMPLETE_BEFORE_GOLD_ACCESS":
        raise RuntimeError("Inference/Gold separation marker missing")
    if manifest.get("script_sha256") != sha256(Path(__file__).resolve()):
        raise RuntimeError("Unified runner changed after inference")
    for path in (FINAL_SOURCE_EVIDENCE, FINAL_DECISIONS):
        if manifest.get("outputs", {}).get(path.name) != sha256(path):
            raise RuntimeError(f"Inference output hash mismatch: {path.name}")
    return manifest


def abstain_diagnostic(e2: dict[str, Any] | None, reason: str) -> str:
    """Refine the coarse E2 abstention without using Gold provenance."""
    if reason != "TEMPORAL_HYPOTHESIS_INCOMPLETE" or not e2:
        return reason
    child_types = [item.get("period_type") for item in e2.get("child_headers") or []]
    if len(child_types) == 2 and set(child_types) == {"POINT_IN_TIME"}:
        return "NO_DURATION_PARENT_FOR_POINT_ENDPOINTS"
    if len(child_types) == 2 and set(child_types) == {"YEAR"}:
        return "NO_DURATION_PARENT_FOR_YEAR_HEADERS"
    if len(child_types) == 4 and set(child_types) == {"YEAR"}:
        return "YTD_PARENT_WITHOUT_QUARTER"
    return reason


def run_final_evaluation() -> None:
    manifest = verify_final_inference()
    decisions = {row["chunk_id"]: row for row in read_jsonl(FINAL_DECISIONS)}
    evidence = {row["chunk_id"]: row for row in read_jsonl(FINAL_SOURCE_EVIDENCE)}
    gold_rows = {row["chunk_id"]: row for row in read_jsonl(GOLD)}
    if set(decisions) != set(gold_rows):
        raise RuntimeError("Candidate universe differs between inference and Gold")
    evaluation_rows = []
    abstain_counts: Counter[tuple[str, str]] = Counter()
    diagnostic_counts: Counter[str] = Counter()
    for chunk_id in sorted(decisions):
        decision = decisions[chunk_id]
        gold = gold_rows[chunk_id]
        gold_keys = canonical_keys((gold.get("gold_provenance") or {}).get("evidence_periods") or [])
        original = sorted(tuple(item) for item in decision["original_period_keys"])
        predicted = sorted(tuple(item) for item in decision["predicted_source_period_keys"])
        final = sorted(tuple(item) for item in decision["final_period_keys"])
        originally_correct = original == gold_keys
        final_correct = final == gold_keys
        corrected = bool(
            decision["chunk_type"] == "table_row" and not originally_correct
            and decision["decision"] == "RECONCILE" and final_correct
        )
        false_correction = bool(
            decision["chunk_type"] == "table_row" and originally_correct
            and decision["decision"] == "RECONCILE" and not final_correct
        )
        wrong_reconcile = bool(
            decision["chunk_type"] == "table_row"
            and decision["decision"] == "RECONCILE" and not final_correct
        )
        if decision["decision"] == "ABSTAIN":
            reason = str(decision["reason"])
            stage = "E1" if reason in {
                "NO_UNIQUE_ROW_MATCH", "TABLE_REGION_NOT_LOCALIZED", "E1_FAILED"
            } else "CONSTRAINT" if reason in {
                "INCOMPLETE_PARENT_GROUP_COVERAGE", "CHILD_PARENT_PERIOD_CONFLICT"
            } else "PAGE" if reason.startswith(("PAGE_PROCESSING_ERROR", "MISSING_SOURCE")) else "E2"
            abstain_counts[(stage, reason)] += 1
            diagnostic_counts[abstain_diagnostic(
                (evidence.get(chunk_id) or {}).get("e2"), reason
            )] += 1
        evaluation_rows.append({
            "chunk_id": chunk_id,
            "chunk_type": decision["chunk_type"],
            "decision": decision["decision"],
            "reason": decision["reason"],
            "originally_temporally_correct": originally_correct,
            "final_temporally_correct": final_correct,
            "corrected_table_mismatch": corrected,
            "false_correction_of_correct_table": false_correction,
            "wrong_reconcile": wrong_reconcile,
            "original_period_keys": json.dumps(original, ensure_ascii=False),
            "predicted_source_period_keys": json.dumps(predicted, ensure_ascii=False),
            "gold_period_keys": json.dumps(gold_keys, ensure_ascii=False),
        })
    with FINAL_EVALUATION.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(evaluation_rows[0]))
        writer.writeheader()
        writer.writerows(evaluation_rows)
    table_rows = [row for row in evaluation_rows if row["chunk_type"] == "table_row"]
    mismatches = [row for row in table_rows if not row["originally_temporally_correct"]]
    correct_tables = [row for row in table_rows if row["originally_temporally_correct"]]
    counts = Counter(row["decision"] for row in evaluation_rows)
    breakdown = [
        {"stage": stage, "reason": reason, "count": count}
        for (stage, reason), count in sorted(
            abstain_counts.items(), key=lambda item: (-item[1], item[0])
        )
    ]
    summary = {
        "classification": "RQ1C_FINAL_POSTHOC_EVALUATION",
        "method_version": manifest["method_version"],
        "candidate_count": len(evaluation_rows),
        "decision_counts": {
            key: counts.get(key, 0)
            for key in ("SKIP", "KEEP_VERIFIED", "RECONCILE", "ABSTAIN")
        },
        "table_candidate_count": len(table_rows),
        "table_temporally_correct_before": len(correct_tables),
        "table_temporal_mismatch_count": len(mismatches),
        "table_mismatches_corrected": sum(row["corrected_table_mismatch"] for row in mismatches),
        "table_mismatches_reconciled_wrong": sum(row["wrong_reconcile"] for row in mismatches),
        "table_mismatches_abstained": sum(row["decision"] == "ABSTAIN" for row in mismatches),
        "table_mismatches_kept_unresolved": sum(row["decision"] == "KEEP_VERIFIED" for row in mismatches),
        "correct_table_candidates_reconciled": sum(row["decision"] == "RECONCILE" for row in correct_tables),
        "false_corrections_of_correct_tables": sum(row["false_correction_of_correct_table"] for row in correct_tables),
        "wrong_period_emissions_all_tables": sum(row["wrong_reconcile"] for row in table_rows),
        "abstain_breakdown": breakdown,
        "abstain_diagnostic_breakdown": [
            {"reason": reason, "count": count}
            for reason, count in diagnostic_counts.most_common()
        ],
        "reference_accessed_only_after_inference_hash_gate": True,
        "gold_path": str(GOLD.relative_to(ROOT)),
        "gold_sha256": sha256(GOLD),
        "inference_output_hashes": manifest["outputs"],
        "evaluation_output": FINAL_EVALUATION.name,
        "evaluation_sha256": sha256(FINAL_EVALUATION),
    }
    write_json(FINAL_SUMMARY, summary)
    post = integrity_snapshot("RQ1C_FINAL_POST")
    pre = json.loads(FINAL_INTEGRITY_PRE.read_text(encoding="utf-8"))
    post["pool_unchanged_from_pre"] = post["pool"]["sha256"] == pre["pool"]["sha256"]
    post["lock_unchanged_from_pre"] = post["lock"]["sha256"] == pre["lock"]["sha256"]
    write_json(FINAL_INTEGRITY_POST, post)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--phase", choices=("infer", "evaluate"), required=True)
    args = parser.parse_args()
    if args.phase == "infer":
        run_final_inference()
    else:
        run_final_evaluation()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())


