"""Milestone 4: freeze and run B1/B2 over all frozen unique candidates.

No Gold, query-level feature, SG-STR prediction, or ranking artifact is read by
this program. B1 and B2 remain conditional on the same sanitized shared E1
localization and the same raw OCR configuration/cache.
"""

from __future__ import annotations

import argparse
import importlib.metadata
import json
import platform
import subprocess
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Iterable, Mapping

from baseline_common import (
    BASELINE_DIR,
    REPO_ROOT,
    build_pipeline_config,
    canonical_json_sha256,
    git_head,
    load_config,
    load_ocr_page,
    load_restricted_candidates,
    ocr_config_hash,
    read_json,
    resolve_repo_path,
    sha256,
    verify_frozen_inputs,
    write_json,
    write_jsonl,
)
from b1_ocr_temporal_rules import (
    abstain_without_page as b1_abstain_without_page,
    infer_b1_candidate,
    skip_non_table as b1_skip_non_table,
)
from b2_table_structure_reparse import infer_b2_candidate, skip_non_table as b2_skip_non_table
from src.parsing.layout_parser import group_words_into_lines
from src.parsing.table_layout_parser import detect_financial_table


RUN_VERSION = "M4_FULL_V2"
PHASE_MARKER = "INFERENCE_COMPLETE_BEFORE_GOLD_ACCESS"
SUPERSEDES = {
    "run_version": "M4_FULL_V1",
    "reason": (
        "The baseline implementation was untracked, so the recorded Git HEAD "
        "did not identify the B1/B2 source snapshot. V2 freezes implementation "
        "in Git first and reruns every candidate without changing either method."
    ),
}
EXPECTED_TOTAL = 841
EXPECTED_TABLE = 345
EXPECTED_TEXT = 496

B1_OUTPUT = BASELINE_DIR / "b1_full_inference.jsonl"
B2_OUTPUT = BASELINE_DIR / "b2_full_inference.jsonl"
B2_INTERMEDIATES = BASELINE_DIR / "b2_full_intermediates.jsonl"
MANIFEST = BASELINE_DIR / "baseline_full_inference_manifest.json"
CACHE_ROOT = BASELINE_DIR / "raw_ocr_cache"
B2_CONFIG_PATH = BASELINE_DIR / "b2_config.json"

FROZEN_SOURCE_FILES = (
    "baseline_common.py",
    "shared_e1.py",
    "temporal_rules.py",
    "b1_ocr_temporal_rules.py",
    "b2_table_structure_reparse.py",
    "run_full_baseline_inference.py",
)


def _run_preflight_tests() -> dict[str, Any]:
    command = [sys.executable, "-B", "-m", "pytest", str(BASELINE_DIR / "tests"), "-q"]
    started = time.perf_counter()
    completed = subprocess.run(
        command,
        cwd=REPO_ROOT,
        text=True,
        capture_output=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    result = {
        "command": "python -B -m pytest data/output/rq1/rq1c/baselines/tests -q",
        "exit_code": completed.returncode,
        "stdout": completed.stdout.strip(),
        "stderr": completed.stderr.strip(),
        "runtime_ms": round((time.perf_counter() - started) * 1000, 3),
    }
    if completed.returncode != 0:
        raise RuntimeError(f"Preflight tests failed: {json.dumps(result, ensure_ascii=False)}")
    return result


def _static_isolation_audit() -> dict[str, Any]:
    forbidden_tokens = (
        "data/gold",
        "candidate_provenance",
        "align_header_value_period",
        "rq1c_source_evidence.jsonl",
        "rq1c_final_decisions.jsonl",
        "c7_child_parent_conflict",
        "c8_parent_group_coverage",
        "known_corrected",
        "known_false_correction",
        "query_provenance",
        "query_period",
    )
    checked = ("b2_table_structure_reparse.py",)
    findings: dict[str, list[str]] = {}
    for name in checked:
        source = (BASELINE_DIR / name).read_text(encoding="utf-8").casefold()
        matches = [token for token in forbidden_tokens if token in source]
        if matches:
            findings[name] = matches
    shared_e1_source = (BASELINE_DIR / "shared_e1.py").read_text(encoding="utf-8")
    required_sanitization_markers = (
        '"sanitized_temporal_fields_removed": True',
        '"raw_region_lines"',
        '"numeric_column_centers"',
    )
    missing_markers = [marker for marker in required_sanitization_markers if marker not in shared_e1_source]
    result = {
        "status": "PASS" if not findings and not missing_markers else "FAIL",
        "checked_files": list(checked),
        "forbidden_token_findings": findings,
        "shared_e1_required_markers_missing": missing_markers,
        "shared_e1_temporal_predictions_exposed": False,
    }
    if result["status"] != "PASS":
        raise RuntimeError(f"Static isolation audit failed: {json.dumps(result, ensure_ascii=False)}")
    return result


def _dependency_versions(base_config: Mapping[str, Any]) -> dict[str, Any]:
    packages: dict[str, str] = {}
    for distribution in ("PyMuPDF", "pytesseract", "Pillow", "pytest"):
        try:
            packages[distribution] = importlib.metadata.version(distribution)
        except importlib.metadata.PackageNotFoundError:
            packages[distribution] = "MISSING"
    tesseract_command = str(base_config["ocr"]["tesseract_cmd"])
    try:
        completed = subprocess.run(
            [tesseract_command, "--version"],
            text=True,
            capture_output=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        )
        tesseract_version = (completed.stdout or completed.stderr).splitlines()[0].strip()
    except OSError as error:
        tesseract_version = f"MISSING: {error}"
    return {
        "python": sys.version,
        "platform": platform.platform(),
        "packages": packages,
        "tesseract": tesseract_version,
    }


def _validate_output_records(
    rows: list[dict[str, Any]],
    expected_ids: set[str],
    *,
    method: str,
) -> dict[str, Any]:
    ids = [str(row.get("chunk_id")) for row in rows]
    unique = set(ids)
    if len(rows) != EXPECTED_TOTAL or len(unique) != EXPECTED_TOTAL or unique != expected_ids:
        raise RuntimeError(
            f"{method} record identity invariant failed: records={len(rows)} "
            f"unique={len(unique)} missing={len(expected_ids - unique)} extra={len(unique - expected_ids)}"
        )
    decisions = Counter(str(row.get("decision")) for row in rows)
    if decisions["SKIP"] != EXPECTED_TEXT:
        raise RuntimeError(f"{method} SKIP invariant failed: {decisions['SKIP']} != {EXPECTED_TEXT}")
    invalid = sorted(set(decisions) - {"SKIP", "KEEP_VERIFIED", "RECONCILE", "ABSTAIN"})
    if invalid:
        raise RuntimeError(f"{method} has invalid decisions: {invalid}")
    unsafe_hold = [
        row["chunk_id"] for row in rows
        if row["decision"] in {"SKIP", "ABSTAIN"}
        and row.get("effective_period_keys") != row.get("extracted_period_keys")
    ]
    if unsafe_hold:
        raise RuntimeError(f"{method} invalid held periods: {unsafe_hold[:5]}")
    reconcile_without_mapping = [
        row["chunk_id"] for row in rows
        if row["decision"] == "RECONCILE"
        and not row.get("predicted_periods")
    ]
    if reconcile_without_mapping:
        raise RuntimeError(f"{method} reconcile without source periods: {reconcile_without_mapping[:5]}")
    return {
        "record_count": len(rows),
        "unique_chunk_id_count": len(unique),
        "decision_counts": dict(sorted(decisions.items())),
        "invalid_decisions": invalid,
        "reconcile_without_source_periods": len(reconcile_without_mapping),
    }


def _b1_coverage(
    rows: Iterable[Mapping[str, Any]], candidate_by_id: Mapping[str, Any],
) -> dict[str, Any]:
    table_rows = [row for row in rows if candidate_by_id[str(row["chunk_id"])].inference.chunk_type == "table_row"]
    e1 = Counter(
        str(((row.get("source_evidence") or {}).get("shared_e1") or {}).get("status") or "NOT_RUN")
        for row in table_rows
    )
    links = [link for row in table_rows for link in (row.get("source_evidence") or {}).get("value_column_links", [])]
    complete_candidates = 0
    for row in table_rows:
        expected = len(candidate_by_id[str(row["chunk_id"])].inference.raw_values)
        candidate_links = (row.get("source_evidence") or {}).get("value_column_links", [])
        if len(candidate_links) == expected and all(link.get("canonical_period") is not None for link in candidate_links):
            complete_candidates += 1
    return {
        "e1_status_counts": dict(sorted(e1.items())),
        "table_candidate_count": len(table_rows),
        "complete_temporal_reconstruction_candidates": complete_candidates,
        "recorded_value_links": len(links),
        "complete_value_links": sum(link.get("canonical_period") is not None for link in links),
    }


def _b2_coverage(
    intermediates: Iterable[Mapping[str, Any]], candidate_by_id: Mapping[str, Any],
) -> dict[str, Any]:
    table_rows = [
        row for row in intermediates
        if candidate_by_id[str(row["chunk_id"])].inference.chunk_type == "table_row"
    ]
    e1 = Counter(str((row.get("shared_e1") or {}).get("status") or "NOT_RUN") for row in table_rows)
    columns = Counter(str((row.get("column_reconstruction") or {}).get("status") or "NOT_RUN") for row in table_rows)
    links = [link for row in table_rows for link in row.get("value_column_mappings", [])]
    complete_candidates = 0
    for row in table_rows:
        expected = len(candidate_by_id[str(row["chunk_id"])].inference.raw_values)
        candidate_links = row.get("value_column_mappings", [])
        if len(candidate_links) == expected and all(link.get("mapping_status") == "PASS" for link in candidate_links):
            complete_candidates += 1
    return {
        "e1_status_counts": dict(sorted(e1.items())),
        "column_reconstruction_status_counts": dict(sorted(columns.items())),
        "table_candidate_count": len(table_rows),
        "complete_temporal_reconstruction_candidates": complete_candidates,
        "recorded_value_links": len(links),
        "complete_value_links": sum(link.get("mapping_status") == "PASS" for link in links),
    }


def _decision_comparison(
    b1_rows: Iterable[Mapping[str, Any]], b2_rows: Iterable[Mapping[str, Any]],
) -> dict[str, Any]:
    b1 = {str(row["chunk_id"]): row for row in b1_rows}
    b2 = {str(row["chunk_id"]): row for row in b2_rows}
    transitions: Counter[str] = Counter()
    b1_emit_b2_abstain: list[str] = []
    b1_abstain_b2_emit: list[str] = []
    for chunk_id in sorted(b1):
        first, second = str(b1[chunk_id]["decision"]), str(b2[chunk_id]["decision"])
        transitions[f"{first}->{second}"] += 1
        if first in {"KEEP_VERIFIED", "RECONCILE"} and second == "ABSTAIN":
            b1_emit_b2_abstain.append(chunk_id)
        if first == "ABSTAIN" and second in {"KEEP_VERIFIED", "RECONCILE"}:
            b1_abstain_b2_emit.append(chunk_id)
    return {
        "decision_transitions": dict(sorted(transitions.items())),
        "b1_emits_b2_abstains": b1_emit_b2_abstain,
        "b1_abstains_b2_emits": b1_abstain_b2_emit,
    }


def _recursive_forbidden_keys(value: Any, path: str = "") -> list[str]:
    forbidden = {"query", "query_id", "query_provenance", "query_periods"}
    findings: list[str] = []
    if isinstance(value, Mapping):
        for key, item in value.items():
            current = f"{path}.{key}" if path else str(key)
            if str(key).casefold() in forbidden:
                findings.append(current)
            findings.extend(_recursive_forbidden_keys(item, current))
    elif isinstance(value, list):
        for index, item in enumerate(value):
            findings.extend(_recursive_forbidden_keys(item, f"{path}[{index}]"))
    return findings


def run_full_inference() -> dict[str, Any]:
    run_started = time.perf_counter()
    print("M4_PREFLIGHT_START", flush=True)
    preflight_tests = _run_preflight_tests()
    static_audit = _static_isolation_audit()
    base_config = load_config()
    b2_config = read_json(B2_CONFIG_PATH)
    integrity_pre = verify_frozen_inputs(base_config)
    candidates = load_restricted_candidates(
        resolve_repo_path(str(base_config["frozen_pool"])), base_config,
    )
    counts = Counter(item.inference.chunk_type for item in candidates)
    if (len(candidates), counts["table_row"], counts["text"]) != (EXPECTED_TOTAL, EXPECTED_TABLE, EXPECTED_TEXT):
        raise RuntimeError(f"Frozen candidate count invariant failed: {len(candidates)}, {dict(counts)}")

    source_hashes = {
        name: sha256(BASELINE_DIR / name) for name in FROZEN_SOURCE_FILES
    }
    config_hashes = {
        "baseline_config.json": sha256(BASELINE_DIR / "baseline_config.json"),
        "b2_config.json": sha256(B2_CONFIG_PATH),
    }
    dependencies = _dependency_versions(base_config)
    print(
        f"M4_FREEZE_COMPLETE version={RUN_VERSION} commit={git_head()} "
        f"candidates={len(candidates)} table={counts['table_row']} text={counts['text']}",
        flush=True,
    )

    b1_results: list[dict[str, Any]] = []
    b2_results: list[dict[str, Any]] = []
    b2_intermediates: list[dict[str, Any]] = []
    grouped: dict[tuple[str, int], list[Any]] = defaultdict(list)
    for bundle in candidates:
        candidate = bundle.inference
        if candidate.chunk_type == "text":
            b1_results.append(b1_skip_non_table(bundle))
            b2_decision, b2_intermediate = b2_skip_non_table(bundle)
            b2_results.append(b2_decision)
            b2_intermediates.append(b2_intermediate)
        elif candidate.source_page is not None:
            grouped[(candidate.source_file, candidate.source_page)].append(bundle)

    pipeline_config = build_pipeline_config(base_config)
    ocr_hash = ocr_config_hash(base_config)
    pdf_dir = resolve_repo_path(str(base_config["pdf_dir"]))
    page_records: list[dict[str, Any]] = []
    pdf_hashes: dict[str, str] = {}
    pdf_page_runtime: Counter[str] = Counter()
    pdf_b1_runtime: Counter[str] = Counter()
    pdf_b2_runtime: Counter[str] = Counter()
    ordered_pages = sorted(grouped)

    for page_index, (source_file, page_number) in enumerate(ordered_pages, start=1):
        page_candidates = sorted(grouped[(source_file, page_number)], key=lambda item: item.inference.chunk_id)
        page_started = time.perf_counter()
        try:
            page_bundle = load_ocr_page(
                pdf_dir / source_file,
                document_id=page_candidates[0].inference.document_id,
                page_number=page_number,
                pipeline_config=pipeline_config,
                cache_root=CACHE_ROOT,
                config_hash=ocr_hash,
            )
            page_result = page_bundle.result
            lines = group_words_into_lines(page_result.words, pipeline_config.line_y_tolerance_ratio)
            layout = detect_financial_table(
                page_result.text,
                page_result.words,
                page_result.width,
                page=page_number,
                page_height=page_result.height,
                config=pipeline_config,
            )
            pdf_hashes[source_file] = page_bundle.pdf_sha256
            ocr_metadata = {
                "cache_hit": page_bundle.cache_hit,
                "ocr_runtime_ms": page_bundle.runtime_ms,
                "mean_confidence": page_result.mean_confidence,
                "word_count": len(page_result.words),
                "orientation_method": page_result.orientation_method,
                "orientation_corrected": page_result.orientation_corrected,
                "pdf_sha256": page_bundle.pdf_sha256,
                "ocr_config_sha256": page_bundle.config_sha256,
            }
            page_b1: list[dict[str, Any]] = []
            page_b2: list[dict[str, Any]] = []
            page_intermediates: list[dict[str, Any]] = []
            for bundle in page_candidates:
                page_b1.append(infer_b1_candidate(
                    bundle,
                    lines=lines,
                    layout=layout,
                    page_width=page_result.width,
                    page_height=page_result.height,
                    ocr_metadata=ocr_metadata,
                    config=base_config,
                ))
                decision, intermediate = infer_b2_candidate(
                    bundle,
                    lines=lines,
                    layout=layout,
                    page_width=page_result.width,
                    page_height=page_result.height,
                    ocr_metadata=ocr_metadata,
                    base_config=base_config,
                    b2_config=b2_config,
                )
                page_b2.append(decision)
                page_intermediates.append(intermediate)
            b1_results.extend(page_b1)
            b2_results.extend(page_b2)
            b2_intermediates.extend(page_intermediates)
            b1_ms = sum(float(row["runtime_ms"]) for row in page_b1)
            b2_ms = sum(float(row["runtime_ms"]) for row in page_b2)
            page_wall = (time.perf_counter() - page_started) * 1000
            pdf_page_runtime[source_file] += page_wall
            pdf_b1_runtime[source_file] += b1_ms
            pdf_b2_runtime[source_file] += b2_ms
            page_records.append({
                "source_file": source_file,
                "source_page": page_number,
                "candidate_count": len(page_candidates),
                "status": "PASS",
                "pdf_sha256": page_bundle.pdf_sha256,
                "ocr_cache_hit": page_bundle.cache_hit,
                "ocr_runtime_ms": page_bundle.runtime_ms,
                "ocr_word_count": len(page_result.words),
                "ocr_mean_confidence": page_result.mean_confidence,
                "b1_inference_ms": round(b1_ms, 3),
                "b2_inference_ms": round(b2_ms, 3),
                "runtime_ms": round(page_wall, 3),
            })
        except Exception as error:
            page_b1 = []
            page_b2 = []
            page_intermediates = []
            for bundle in page_candidates:
                page_b1.append(b1_abstain_without_page(
                    bundle, "PAGE_PROCESSING_ERROR", f"{type(error).__name__}: {error}",
                ))
                decision, intermediate = infer_b2_candidate(
                    bundle,
                    lines=None,
                    layout=None,
                    page_width=None,
                    page_height=None,
                    ocr_metadata={"error_type": type(error).__name__, "error": str(error)},
                    base_config=base_config,
                    b2_config=b2_config,
                )
                page_b2.append(decision)
                page_intermediates.append(intermediate)
            b1_results.extend(page_b1)
            b2_results.extend(page_b2)
            b2_intermediates.extend(page_intermediates)
            page_wall = (time.perf_counter() - page_started) * 1000
            pdf_page_runtime[source_file] += page_wall
            page_records.append({
                "source_file": source_file,
                "source_page": page_number,
                "candidate_count": len(page_candidates),
                "status": "FAIL",
                "error_type": type(error).__name__,
                "error": str(error),
                "runtime_ms": round(page_wall, 3),
            })
        print(
            f"M4_PAGE {page_index}/{len(ordered_pages)} pdf={source_file} page={page_number} "
            f"candidates={len(page_candidates)} status={page_records[-1]['status']} "
            f"cache={page_records[-1].get('ocr_cache_hit', False)}",
            flush=True,
        )

    b1_results.sort(key=lambda row: str(row["chunk_id"]))
    b2_results.sort(key=lambda row: str(row["chunk_id"]))
    b2_intermediates.sort(key=lambda row: str(row["chunk_id"]))
    expected_ids = {item.inference.chunk_id for item in candidates}
    b1_validation = _validate_output_records(b1_results, expected_ids, method="B1")
    b2_validation = _validate_output_records(b2_results, expected_ids, method="B2")
    intermediate_ids = [str(row["chunk_id"]) for row in b2_intermediates]
    if len(intermediate_ids) != EXPECTED_TOTAL or len(set(intermediate_ids)) != EXPECTED_TOTAL or set(intermediate_ids) != expected_ids:
        raise RuntimeError("B2 intermediate identity invariant failed")
    forbidden_key_findings = []
    for label, rows in (("b1", b1_results), ("b2", b2_results), ("b2_intermediate", b2_intermediates)):
        for row in rows:
            findings = _recursive_forbidden_keys(row)
            if findings:
                forbidden_key_findings.append({"artifact": label, "chunk_id": row["chunk_id"], "paths": findings})
    if forbidden_key_findings:
        raise RuntimeError(f"Forbidden query keys reached outputs: {forbidden_key_findings[:3]}")

    candidate_by_id = {item.inference.chunk_id: item for item in candidates}
    b1_coverage = _b1_coverage(b1_results, candidate_by_id)
    b2_coverage = _b2_coverage(b2_intermediates, candidate_by_id)
    comparison = _decision_comparison(b1_results, b2_results)
    b1_reasons = Counter(str(row["decision_reason"]) for row in b1_results if row["decision"] == "ABSTAIN")
    b2_reasons = Counter(str(row["decision_reason"]) for row in b2_results if row["decision"] == "ABSTAIN")

    write_jsonl(B1_OUTPUT, b1_results)
    write_jsonl(B2_OUTPUT, b2_results)
    write_jsonl(B2_INTERMEDIATES, b2_intermediates)
    integrity_post = verify_frozen_inputs(base_config)
    if integrity_post != integrity_pre:
        raise RuntimeError("Frozen inputs changed during full inference")

    pages_by_pdf: dict[str, dict[str, Any]] = {}
    for source_file in sorted({record["source_file"] for record in page_records}):
        selected_pages = [record for record in page_records if record["source_file"] == source_file]
        pages_by_pdf[source_file] = {
            "page_count": len(selected_pages),
            "candidate_count": sum(int(record["candidate_count"]) for record in selected_pages),
            "pass_pages": sum(record["status"] == "PASS" for record in selected_pages),
            "fail_pages": sum(record["status"] == "FAIL" for record in selected_pages),
            "cache_hits": sum(bool(record.get("ocr_cache_hit")) for record in selected_pages),
            "shared_page_processing_runtime_ms": round(pdf_page_runtime[source_file], 3),
            "b1_candidate_inference_runtime_ms": round(pdf_b1_runtime[source_file], 3),
            "b2_candidate_inference_runtime_ms": round(pdf_b2_runtime[source_file], 3),
        }

    manifest = {
        "run_version": RUN_VERSION,
        "supersedes": SUPERSEDES,
        "method": "b1_and_b2_full_inference",
        "milestone": "M4_FULL_INFERENCE",
        "protocol": "conditional_shared_E1_localization",
        "phase_marker": PHASE_MARKER,
        "query_or_gold_used": False,
        "ranking_evaluation_run": False,
        "sgstr_e2_or_decisions_used": False,
        "git_head": git_head(),
        "preflight": {
            "unit_and_integrity_tests": preflight_tests,
            "static_isolation_audit": static_audit,
            "frozen_integrity": integrity_pre,
        },
        "freeze": {
            "source_sha256": source_hashes,
            "config_sha256": config_hashes,
            "baseline_config_canonical_sha256": canonical_json_sha256(base_config),
            "b2_config_canonical_sha256": canonical_json_sha256(b2_config),
            "ocr_config_sha256": ocr_hash,
            "ocr_config": base_config["ocr"],
            "shared_e1_thresholds": base_config["shared_e1"],
            "b1_thresholds": base_config["b1"],
            "b2_thresholds": {
                "numeric_columns": b2_config["numeric_columns"],
                "headers": b2_config["headers"],
            },
            "source_normalization_rules": {
                "shared_e1_text": "Unicode NFD + casefold + diacritic removal + non-alphanumeric whitespace normalization",
                "shared_e1_numeric": "parentheses/leading-minus sign preservation + digit-only signature",
                "temporal_text": "Unicode NFD + casefold + diacritic removal + non-alphanumeric whitespace normalization",
                "period_keys": "src.utils.provenance_matching.period_key(reporting=False)",
            },
            "dependencies": dependencies,
        },
        "inputs": {
            "candidate_counts": {
                "unique": len(candidates),
                "table_row": counts["table_row"],
                "text": counts["text"],
            },
            "frozen_integrity_pre": integrity_pre,
            "frozen_integrity_post": integrity_post,
            "pdf_sha256": pdf_hashes,
        },
        "page_processing": {
            "counts": {
                "total": len(page_records),
                "pass": sum(record["status"] == "PASS" for record in page_records),
                "fail": sum(record["status"] == "FAIL" for record in page_records),
                "cache_hits": sum(bool(record.get("ocr_cache_hit")) for record in page_records),
                "cache_misses": sum(record["status"] == "PASS" and not record.get("ocr_cache_hit") for record in page_records),
            },
            "by_pdf": pages_by_pdf,
            "pages": page_records,
        },
        "b1": {
            "validation": b1_validation,
            "coverage": b1_coverage,
            "abstain_reason_counts": dict(sorted(b1_reasons.items())),
        },
        "b2": {
            "validation": b2_validation,
            "coverage": b2_coverage,
            "abstain_reason_counts": dict(sorted(b2_reasons.items())),
            "intermediate_record_count": len(b2_intermediates),
        },
        "comparison": comparison,
        "output_forbidden_query_key_findings": forbidden_key_findings,
        "outputs": {
            "b1": {
                "path": str(B1_OUTPUT.relative_to(REPO_ROOT)),
                "sha256": sha256(B1_OUTPUT),
                "record_count": len(b1_results),
            },
            "b2": {
                "path": str(B2_OUTPUT.relative_to(REPO_ROOT)),
                "sha256": sha256(B2_OUTPUT),
                "record_count": len(b2_results),
            },
            "b2_intermediates": {
                "path": str(B2_INTERMEDIATES.relative_to(REPO_ROOT)),
                "sha256": sha256(B2_INTERMEDIATES),
                "record_count": len(b2_intermediates),
            },
        },
        "runtime_ms": round((time.perf_counter() - run_started) * 1000, 3),
    }
    write_json(MANIFEST, manifest)
    print(
        f"M4_FULL_INFERENCE_COMPLETE version={RUN_VERSION} "
        f"b1={len(b1_results)} b2={len(b2_results)} pages={len(page_records)} "
        f"runtime_ms={manifest['runtime_ms']}",
        flush=True,
    )
    return manifest


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=("full-inference",), default="full-inference")
    args = parser.parse_args()
    if args.mode == "full-inference":
        run_full_inference()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

