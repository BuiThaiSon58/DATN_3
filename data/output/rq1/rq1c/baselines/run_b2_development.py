"""Run only the approved Milestone-3 B2 development smoke test."""

from __future__ import annotations

import argparse
import time
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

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
    read_jsonl,
    resolve_repo_path,
    sha256,
    verify_frozen_inputs,
    write_json,
    write_jsonl,
)
from b2_table_structure_reparse import infer_b2_candidate
from src.parsing.layout_parser import group_words_into_lines
from src.parsing.table_layout_parser import detect_financial_table


OUTPUT = BASELINE_DIR / "b2_development_inference.jsonl"
INTERMEDIATES = BASELINE_DIR / "b2_table_intermediates.jsonl"
MANIFEST = BASELINE_DIR / "b2_development_manifest.json"
CACHE_ROOT = BASELINE_DIR / "raw_ocr_cache"
B2_CONFIG_PATH = BASELINE_DIR / "b2_config.json"


def select_development_subset(candidates: list[Any]) -> list[Any]:
    table = [item for item in candidates if item.inference.chunk_type == "table_row"]
    first_page: dict[str, int] = {}
    for item in table:
        candidate = item.inference
        if candidate.source_page is None:
            continue
        current = first_page.get(candidate.source_file)
        first_page[candidate.source_file] = candidate.source_page if current is None else min(current, candidate.source_page)
    return [
        item for item in table
        if item.inference.source_page == first_page.get(item.inference.source_file)
    ]


def _safe_b1_comparison(results: list[dict[str, Any]]) -> dict[str, Any]:
    """Post-inference development comparison; never feeds B2 decisions."""
    path = BASELINE_DIR / "b1_development_inference.jsonl"
    if not path.is_file():
        return {"status": "MISSING", "path": str(path.relative_to(REPO_ROOT))}
    b1 = {str(row["chunk_id"]): row for row in read_jsonl(path)}
    improved = []
    worse = []
    transitions: Counter[str] = Counter()
    for row in results:
        previous = b1.get(str(row["chunk_id"]))
        if previous is None:
            continue
        old, new = str(previous["decision"]), str(row["decision"])
        transitions[f"{old}->{new}"] += 1
        if old == "ABSTAIN" and new in {"KEEP_VERIFIED", "RECONCILE"}:
            improved.append(row["chunk_id"])
        if old in {"KEEP_VERIFIED", "RECONCILE"} and new == "ABSTAIN":
            worse.append(row["chunk_id"])
    return {
        "status": "POST_INFERENCE_ONLY",
        "used_by_b2_inference": False,
        "path": str(path.relative_to(REPO_ROOT)),
        "sha256": sha256(path),
        "decision_transitions": dict(sorted(transitions.items())),
        "b1_abstain_b2_complete": improved,
        "b2_worse_than_b1": worse,
    }


def run_development_smoke() -> dict[str, Any]:
    started = time.perf_counter()
    base_config = load_config()
    b2_config = read_json(B2_CONFIG_PATH)
    integrity_pre = verify_frozen_inputs(base_config)
    candidates = load_restricted_candidates(resolve_repo_path(str(base_config["frozen_pool"])), base_config)
    selected = select_development_subset(candidates)
    grouped: dict[tuple[str, int], list[Any]] = defaultdict(list)
    for item in selected:
        candidate = item.inference
        if candidate.source_page is not None:
            grouped[(candidate.source_file, candidate.source_page)].append(item)

    pipeline_config = build_pipeline_config(base_config)
    ocr_hash = ocr_config_hash(base_config)
    pdf_dir = resolve_repo_path(str(base_config["pdf_dir"]))
    results: list[dict[str, Any]] = []
    intermediates: list[dict[str, Any]] = []
    page_records: list[dict[str, Any]] = []
    pdf_hashes: dict[str, str] = {}

    for source_file, page_number in sorted(grouped):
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
            for item in page_candidates:
                decision, intermediate = infer_b2_candidate(
                    item,
                    lines=lines,
                    layout=layout,
                    page_width=page_result.width,
                    page_height=page_result.height,
                    ocr_metadata=ocr_metadata,
                    base_config=base_config,
                    b2_config=b2_config,
                )
                results.append(decision)
                intermediates.append(intermediate)
            page_records.append({
                "source_file": source_file,
                "source_page": page_number,
                "candidate_count": len(page_candidates),
                "pdf_sha256": page_bundle.pdf_sha256,
                "ocr_cache_hit": page_bundle.cache_hit,
                "ocr_word_count": len(page_result.words),
                "ocr_mean_confidence": page_result.mean_confidence,
                "runtime_ms": round((time.perf_counter() - page_started) * 1000, 3),
                "status": "PASS",
            })
        except Exception as error:
            for item in page_candidates:
                candidate = item.inference
                decision, intermediate = infer_b2_candidate(
                    item,
                    lines=None,
                    layout=None,
                    page_width=None,
                    page_height=None,
                    ocr_metadata={"error_type": type(error).__name__, "error": str(error)},
                    base_config=base_config,
                    b2_config=b2_config,
                )
                results.append(decision)
                intermediates.append(intermediate)
            page_records.append({
                "source_file": source_file,
                "source_page": page_number,
                "candidate_count": len(page_candidates),
                "runtime_ms": round((time.perf_counter() - page_started) * 1000, 3),
                "status": "FAIL",
                "error_type": type(error).__name__,
                "error": str(error),
            })

    results.sort(key=lambda row: str(row["chunk_id"]))
    intermediates.sort(key=lambda row: str(row["chunk_id"]))
    if len(results) != len(selected) or len({row["chunk_id"] for row in results}) != len(results):
        raise RuntimeError("B2 development output count/uniqueness check failed")
    if {row["chunk_id"] for row in results} != {row["chunk_id"] for row in intermediates}:
        raise RuntimeError("B2 decision/intermediate key mismatch")

    write_jsonl(INTERMEDIATES, intermediates)
    write_jsonl(OUTPUT, results)
    integrity_post = verify_frozen_inputs(base_config)
    if integrity_post != integrity_pre:
        raise RuntimeError("Frozen inputs changed during B2 development inference")

    decision_counts = Counter(str(row["decision"]) for row in results)
    reason_counts = Counter(str(row["decision_reason"]) for row in results)
    e1_counts = Counter(str((row.get("shared_e1") or {}).get("status")) for row in intermediates)
    reconstruct_counts = Counter(str((row.get("column_reconstruction") or {}).get("status")) for row in intermediates)
    all_mappings = [mapping for row in intermediates for mapping in row.get("value_column_mappings", [])]
    complete_mappings = sum(mapping.get("mapping_status") == "PASS" for mapping in all_mappings)
    multi_parent = [
        row["chunk_id"] for row in intermediates
        if len(row.get("reconstructed_columns", [])) >= 4
        and len({cell["cell_id"] for cell in row.get("header_cells", []) if cell.get("role") == "TEMPORAL_PARENT"}) >= 2
    ]
    comparison = _safe_b1_comparison(results)
    source_files = [
        BASELINE_DIR / name for name in (
            "baseline_common.py",
            "shared_e1.py",
            "temporal_rules.py",
            "b2_table_structure_reparse.py",
            "run_b2_development.py",
        )
    ]
    manifest = {
        "method": "b2_table_structure_reparse",
        "milestone": "M3_DEVELOPMENT_SMOKE",
        "protocol": "conditional_shared_E1_localization",
        "phase": "DEVELOPMENT_INFERENCE_COMPLETE_BEFORE_GOLD_ACCESS",
        "query_or_gold_used": False,
        "sgstr_e2_or_decisions_used": False,
        "b1_used_by_inference": False,
        "selection": {
            "rule": b2_config["development_selection"]["rule"],
            "uses_gold": False,
            "selected_candidate_count": len(selected),
            "selected_page_count": len(grouped),
            "development_exposed_four_column_multi_parent_chunk_ids": multi_parent,
        },
        "frozen_integrity_pre": integrity_pre,
        "frozen_integrity_post": integrity_post,
        "git_head": git_head(),
        "config": {
            "base_path": str((BASELINE_DIR / "baseline_config.json").relative_to(REPO_ROOT)),
            "base_sha256": sha256(BASELINE_DIR / "baseline_config.json"),
            "b2_path": str(B2_CONFIG_PATH.relative_to(REPO_ROOT)),
            "b2_sha256": sha256(B2_CONFIG_PATH),
            "b2_canonical_sha256": canonical_json_sha256(b2_config),
            "ocr_sha256": ocr_hash,
            "ocr": base_config["ocr"],
            "shared_e1": base_config["shared_e1"],
            "b2": {
                "numeric_columns": b2_config["numeric_columns"],
                "headers": b2_config["headers"],
            },
        },
        "pdf_sha256": pdf_hashes,
        "pages": page_records,
        "e1_status_counts": dict(sorted(e1_counts.items())),
        "column_reconstruction_status_counts": dict(sorted(reconstruct_counts.items())),
        "decision_counts": dict(sorted(decision_counts.items())),
        "decision_reason_counts": dict(sorted(reason_counts.items())),
        "value_mapping_counts": {
            "recorded": len(all_mappings),
            "complete": complete_mappings,
            "abstained": len(all_mappings) - complete_mappings,
        },
        "b1_post_inference_comparison": comparison,
        "source_sha256": {path.name: sha256(path) for path in source_files},
        "outputs": {
            "decision": {
                "path": str(OUTPUT.relative_to(REPO_ROOT)),
                "sha256": sha256(OUTPUT),
                "record_count": len(results),
            },
            "intermediates": {
                "path": str(INTERMEDIATES.relative_to(REPO_ROOT)),
                "sha256": sha256(INTERMEDIATES),
                "record_count": len(intermediates),
            },
        },
        "runtime_ms": round((time.perf_counter() - started) * 1000, 3),
    }
    write_json(MANIFEST, manifest)
    return manifest


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=("development-smoke",), default="development-smoke")
    args = parser.parse_args()
    if args.mode == "development-smoke":
        manifest = run_development_smoke()
        print(
            "B2_DEVELOPMENT_COMPLETE "
            f"records={manifest['outputs']['decision']['record_count']} "
            f"runtime_ms={manifest['runtime_ms']}"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

