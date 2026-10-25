"""Run the approved Milestone-2 B1 development smoke inference only."""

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
    resolve_repo_path,
    sha256,
    verify_frozen_inputs,
    write_json,
    write_jsonl,
)
from b1_ocr_temporal_rules import abstain_without_page, infer_b1_candidate
from src.parsing.layout_parser import group_words_into_lines
from src.parsing.table_layout_parser import detect_financial_table


OUTPUT = BASELINE_DIR / "b1_development_inference.jsonl"
MANIFEST = BASELINE_DIR / "b1_development_manifest.json"
CACHE_ROOT = BASELINE_DIR / "raw_ocr_cache"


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


def run_development_smoke() -> dict[str, Any]:
    started = time.perf_counter()
    config = load_config()
    integrity_pre = verify_frozen_inputs(config)
    pool_path = resolve_repo_path(str(config["frozen_pool"]))
    candidates = load_restricted_candidates(pool_path, config)
    selected = select_development_subset(candidates)
    grouped: dict[tuple[str, int], list[Any]] = defaultdict(list)
    for item in selected:
        candidate = item.inference
        if candidate.source_page is not None:
            grouped[(candidate.source_file, candidate.source_page)].append(item)

    pipeline_config = build_pipeline_config(config)
    ocr_hash = ocr_config_hash(config)
    pdf_dir = resolve_repo_path(str(config["pdf_dir"]))
    results: list[dict[str, Any]] = []
    page_records: list[dict[str, Any]] = []
    pdf_hashes: dict[str, str] = {}

    for source_file, page_number in sorted(grouped):
        page_candidates = sorted(grouped[(source_file, page_number)], key=lambda item: item.inference.chunk_id)
        pdf_path = pdf_dir / source_file
        page_started = time.perf_counter()
        try:
            page_bundle = load_ocr_page(
                pdf_path,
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
                results.append(infer_b1_candidate(
                    item,
                    lines=lines,
                    layout=layout,
                    page_width=page_result.width,
                    page_height=page_result.height,
                    ocr_metadata=ocr_metadata,
                    config=config,
                ))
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
        except Exception as error:  # page failure must become audited abstentions
            for item in page_candidates:
                results.append(abstain_without_page(
                    item,
                    "PAGE_PROCESSING_ERROR",
                    f"{type(error).__name__}: {error}",
                ))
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
    if len(results) != len(selected) or len({row["chunk_id"] for row in results}) != len(results):
        raise RuntimeError("Development output count/uniqueness check failed")
    write_jsonl(OUTPUT, results)
    integrity_post = verify_frozen_inputs(config)
    if integrity_post != integrity_pre:
        raise RuntimeError("Frozen inputs changed during development inference")

    source_files = [
        BASELINE_DIR / name for name in (
            "baseline_common.py",
            "shared_e1.py",
            "temporal_rules.py",
            "b1_ocr_temporal_rules.py",
            "run_baseline_inference.py",
        )
    ]
    decision_counts = Counter(str(row["decision"]) for row in results)
    reason_counts = Counter(str(row["decision_reason"]) for row in results)
    manifest = {
        "method": "b1_ocr_temporal_rules",
        "milestone": "M2_DEVELOPMENT_SMOKE",
        "protocol": "conditional_shared_E1_localization",
        "phase": "DEVELOPMENT_INFERENCE_COMPLETE_BEFORE_GOLD_ACCESS",
        "query_or_gold_used": False,
        "sgstr_e2_or_decisions_used": False,
        "selection": {
            "rule": config["development_selection"]["rule"],
            "uses_gold": False,
            "selected_candidate_count": len(selected),
            "selected_page_count": len(grouped),
        },
        "frozen_integrity_pre": integrity_pre,
        "frozen_integrity_post": integrity_post,
        "git_head": git_head(),
        "config": {
            "path": str((BASELINE_DIR / "baseline_config.json").relative_to(REPO_ROOT)),
            "sha256": sha256(BASELINE_DIR / "baseline_config.json"),
            "canonical_sha256": canonical_json_sha256(config),
            "ocr_sha256": ocr_hash,
            "ocr": config["ocr"],
            "shared_e1": config["shared_e1"],
            "b1": config["b1"],
        },
        "pdf_sha256": pdf_hashes,
        "pages": page_records,
        "decision_counts": dict(sorted(decision_counts.items())),
        "decision_reason_counts": dict(sorted(reason_counts.items())),
        "source_sha256": {
            path.name: sha256(path) for path in source_files
        },
        "output": {
            "path": str(OUTPUT.relative_to(REPO_ROOT)),
            "sha256": sha256(OUTPUT),
            "record_count": len(results),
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
            "B1_DEVELOPMENT_COMPLETE "
            f"records={manifest['output']['record_count']} "
            f"runtime_ms={manifest['runtime_ms']}"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

