#!/usr/bin/env python3
"""Re-run SG-STR on the deferred 35-PDF audit set, outside active evaluation."""

from __future__ import annotations

import argparse
import copy
import hashlib
import importlib.util
import json
import sys
import time
from collections import Counter, defaultdict
from functools import partial
from pathlib import Path


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
PIPELINE = ROOT / "chunk" / "pipeline_v2"
LEGACY_PATH = ROOT / "data" / "gold" / "rq1" / "rq1c_audit" / "experiment" / "run_rq1c.py"
RELATIVE_PATH = HERE / "temporal_pipeline.py"
DEFAULT_ROOT = ROOT / "chunk" / "benchmark" / "data/adaptation/pdf"
sys.path.insert(0, str(PIPELINE))
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))

from ablations.pre_hsv import c8_pre_verified_membership_contract
from src.parsing.layout_parser import group_words_into_lines  # noqa: E402
from src.parsing.table_layout_parser import detect_financial_table  # noqa: E402
from src.schemas.models import OCRWord, PipelineConfig  # noqa: E402
from sgstr_checks.decision import make_final_decision, self_check_constraints
from sgstr_checks.hsv import c8_parent_group_coverage
from source_access import add_source_access_arguments, read_cached_page, read_document_source, source_ocr_config


def load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def read_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8-sig").splitlines() if line]


def write_jsonl(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        "".join(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n" for row in rows),
        encoding="utf-8",
    )


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def page_geometry(pdf_path: Path, cache_root: Path, document_id: str, page: int) -> tuple[dict, str]:
    return read_cached_page(pdf_path, cache_root / document_id, page)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--deferred-root", type=Path, default=DEFAULT_ROOT)
    parser.add_argument(
        "--chunking-root", type=Path,
        help="Directory containing chunks_clean.jsonl and ocr_cache, if separate from the PDFs.",
    )
    parser.add_argument("--output-dir", type=Path, default=ROOT / "chunk/benchmark/results/adaptation/sgstr")
    parser.add_argument("--e2-change-level", choices=("ABC", "SEMANTIC_V3"), default="SEMANTIC_V3")
    parser.add_argument(
        "--include-pdf-manifest",
        type=Path,
        help="Optional JSONL manifest containing source_file values to include.",
    )
    parser.add_argument(
        "--semantic-publication-gate", action="store_true",
        help="Apply common applicability verification and delayed publication.",
    )
    parser.add_argument(
        "--c8-contract",
        choices=("verified_membership", "pre_verified_membership"),
        default="verified_membership",
        help=(
            "C8 contract to evaluate. 'verified_membership' is the main method; "
            "'pre_verified_membership' is the frozen ablation."
        ),
    )
    add_source_access_arguments(parser)
    args = parser.parse_args()
    deferred_root = args.deferred_root.resolve()
    chunking_root = (args.chunking_root or (DEFAULT_ROOT.parent / "chunks" if deferred_root == DEFAULT_ROOT else deferred_root / "chunking")).resolve()
    chunks_path = chunking_root / "chunks_clean.jsonl"
    if not chunks_path.exists():
        raise FileNotFoundError(chunks_path)
    if args.output_dir.exists() and any(args.output_dir.iterdir()):
        raise FileExistsError(f"Refusing to overwrite non-empty output: {args.output_dir}")

    legacy = load_module("independent_folder_legacy", LEGACY_PATH)
    relative = load_module("independent_folder_relative", RELATIVE_PATH)
    self_check_constraints()
    hsv_check = c8_parent_group_coverage
    if args.c8_contract == "pre_verified_membership":
        hsv_check = partial(c8_pre_verified_membership_contract, legacy)
    included_source_files = None
    if args.include_pdf_manifest:
        manifest_rows = read_jsonl(args.include_pdf_manifest.resolve())
        included_source_files = {
            str(row["source_file"]) for row in manifest_rows if row.get("source_file")
        }
        if not included_source_files:
            raise RuntimeError("PDF subset manifest contains no source_file values")
    chunks = [
        row for row in read_jsonl(chunks_path)
        if row.get("chunk_type") == "table_row"
        and (
            included_source_files is None
            or str(row.get("source_file")) in included_source_files
        )
    ]
    if not chunks:
        raise RuntimeError("No table rows matched the requested PDF subset")
    candidates = {row["chunk_id"]: relative.adapt_chunk(row) for row in chunks}
    grouped: dict[tuple[str, int], list[str]] = defaultdict(list)
    source_candidates: dict[str, dict[int, list[dict]]] = defaultdict(lambda: defaultdict(list))
    for row in chunks:
        document, page, chunk_id = str(row["document_id"]), int(row["page"]), str(row["chunk_id"])
        grouped[(document, page)].append(chunk_id)
        source_candidates[document][page].append(candidates[chunk_id])

    config = PipelineConfig(table_allow_single_row=True)
    cache_root = chunking_root / "ocr_cache"
    decisions: list[dict] = []
    evidence: list[dict] = []
    pages: list[dict] = []
    source_audit: list[dict] = []
    source_documents = {}
    temporal_context_cache: dict[str, dict] = {}
    ocr_config = source_ocr_config(legacy.repo_config) if args.source_ocr_fallback else None
    started = time.perf_counter()
    for page_index, ((document_id, page), chunk_ids) in enumerate(sorted(grouped.items()), 1):
        sample = candidates[chunk_ids[0]]
        pdf_path = deferred_root / str(sample["source_file"])
        if not pdf_path.exists():
            raise FileNotFoundError(pdf_path)
        detail = (sample.get("document_metadata") or {}).get("reporting_period_detail")
        if document_id not in temporal_context_cache:
            source = read_document_source(
                pdf_path, document_id, cache_root / document_id, source_candidates[document_id],
                ocr_config=ocr_config, ignore_saved=args.ignore_source_cache,
            )
            source_documents[document_id] = source
            source_audit.extend(source.audit)
            temporal_context_cache[document_id] = relative.load_document_temporal_context(
                pdf_path, "independent", document_id, detail, page_texts=source.page_texts,
            )
        temporal_context = temporal_context_cache[document_id]
        source = source_documents[document_id]
        geometry, geometry_source = source.table_pages.pop(page)
        if not source.table_pages:
            del source_documents[document_id]
        words = [OCRWord.from_dict(word) for word in geometry.get("words") or []]
        layout = detect_financial_table(
            str(geometry.get("text") or ""),
            words,
            int(geometry.get("width") or 1),
            page=page,
            page_height=int(geometry.get("height") or 1),
            reporting_period_detail=temporal_context,
            config=config,
        )
        lines = group_words_into_lines(words, config.line_y_tolerance_ratio)
        for chunk_id in chunk_ids:
            candidate = candidates[chunk_id]
            e1 = legacy.locate_source_row(candidate, lines, layout)
            e2 = legacy.align_header_value_period(candidate, lines, int(geometry.get("width") or 1), e1)
            enrichment_args = (
                e1.get("table_region"),
                legacy,
                temporal_context,
                (candidate.get("context") or {}).get("statement_type"),
                str(geometry.get("text") or ""),
            )
            enrichment_kwargs = {
                "page_lines": lines,
                "source_row": e1.get("selected"),
                "page_number": page,
            }
            if args.e2_change_level == "ABC":
                e2 = relative.enrich_relative_parent_evidence(
                    e2, *enrichment_args, change_level="ABC", **enrichment_kwargs,
                )
            else:
                # Keep the same selective Semantic V3 activation policy used by
                # the dev/test runner: preserve every verified V2 mapping and
                # invoke V3 only for its explicitly supported failure families.
                v2_e2 = relative.enrich_relative_parent_evidence(
                    copy.deepcopy(e2), *enrichment_args,
                    change_level="SEMANTIC_V2", **enrichment_kwargs,
                )
                v2_failure_reason = str(v2_e2.get("failure_reason") or "")
                v3_eligible_failures = {
                    "RELATIVE_PERIOD_RELATION_UNDEFINED",
                    "TEMPORAL_SEMANTICS_UNRESOLVED",
                    "HEADER_CONTEXT_INCOMPLETE",
                }
                v3_attempted = (
                    v2_e2.get("status") != "PASS"
                    and v2_failure_reason in v3_eligible_failures
                )
                e2 = (
                    relative.enrich_relative_parent_evidence(
                        copy.deepcopy(e2), *enrichment_args,
                        change_level="SEMANTIC_V3", **enrichment_kwargs,
                    )
                    if v3_attempted else v2_e2
                )
                if isinstance(e2.get("temporal_resolution_audit"), dict):
                    if v2_e2.get("status") == "PASS":
                        activation = "V2_PASS_PRESERVED"
                    elif v3_attempted:
                        activation = "V2_FAIL_TARGETED_RECOVERY_ATTEMPTED"
                    else:
                        activation = "V2_FAIL_SAFETY_PRESERVED"
                    e2["temporal_resolution_audit"]["v3_activation"] = activation
                    e2["temporal_resolution_audit"]["v2_failure_reason"] = (
                        None if v2_e2.get("status") == "PASS"
                        else v2_failure_reason
                    )
            if args.semantic_publication_gate:
                e2 = relative.apply_table_temporal_applicability_gate(e2)
            decision = make_final_decision(candidate, e1, e2, hsv_check=hsv_check)
            if args.semantic_publication_gate:
                e2 = relative.finalize_temporal_publication(e2, decision)
            decision.update({
                "population": "DEFERRED_35PDF",
                "schema_version": f"sgstr_deferred_{args.e2_change_level.casefold()}",
            })
            decisions.append(decision)
            evidence.append({
                "chunk_id": chunk_id,
                "population": "DEFERRED_35PDF",
                "geometry_source": geometry_source,
                "e1": e1,
                "e2": e2,
            })
        pages.append({
            "document_id": document_id,
            "page": page,
            "candidate_count": len(chunk_ids),
            "geometry_source": geometry_source,
            "opening_balance_source": temporal_context.get("opening_balance_source"),
            "opening_balance_status": temporal_context.get("opening_balance_status"),
        })
        if page_index % 25 == 0 or page_index == len(grouped):
            print(f"SGSTR_INDEPENDENT_PAGE {page_index}/{len(grouped)}", flush=True)

    decisions.sort(key=lambda row: row["chunk_id"])
    evidence.sort(key=lambda row: row["chunk_id"])
    args.output_dir.mkdir(parents=True, exist_ok=True)
    decisions_path = args.output_dir / "decisions.jsonl"
    evidence_path = args.output_dir / "source_evidence.jsonl"
    pages_path = args.output_dir / "page_processing.jsonl"
    write_jsonl(decisions_path, decisions)
    write_jsonl(evidence_path, evidence)
    write_jsonl(pages_path, pages)
    c8_record_status_counts = Counter(
        ((row.get("constraints") or {}).get("c8_parent_group_coverage") or {}).get(
            "status", "C8_NOT_APPLICABLE"
        )
        for row in decisions
    )
    c8_group_status_counts = Counter()
    for row in decisions:
        c8_result = ((row.get("constraints") or {}).get("c8_parent_group_coverage") or {})
        for group in c8_result.get("parent_group_checks") or []:
            c8_group_status_counts[str(group.get("c8_status") or "C8_UNVERIFIED")] += 1
    c8_eligible = sum(
        c8_record_status_counts.get(status, 0)
        for status in ("C8_PASSED", "C8_BLOCKED", "C8_UNVERIFIED")
    )
    c8_evaluated = sum(
        c8_record_status_counts.get(status, 0)
        for status in ("C8_PASSED", "C8_BLOCKED")
    )
    manifest = {
        "schema_version": "sgstr_deferred_semantic_v3_run_v1",
        "implementation": f"RQ1C_E1_E2_SCOPED_TEMPORAL_RESOLVER_C8_C7_{args.e2_change_level}",
        "e2_change_level": args.e2_change_level,
        "pdf_root": str(deferred_root),
        "chunking_root": str(chunking_root),
        "semantic_publication_gate": bool(args.semantic_publication_gate),
        "c8_contract": args.c8_contract,
        "publication_lifecycle": (
            "PROPOSE_THEN_ATOMIC_COMMIT_AFTER_C8_C7"
            if args.semantic_publication_gate else "LEGACY_EARLY_PUBLICATION"
        ),
        "status": "INFERENCE_COMPLETE_NO_GOLD_ACCESS",
        "records": len(decisions),
        "pages": len(grouped),
        "documents": len({row["document_id"] for row in chunks}),
        "include_pdf_manifest": (
            str(args.include_pdf_manifest.resolve()) if args.include_pdf_manifest else None
        ),
        "included_source_files": sorted(included_source_files or []),
        "decision_counts": dict(Counter(row.get("decision") for row in decisions)),
        "decision_reason_counts": dict(Counter(row.get("reason") for row in decisions)),
        "e1_status_counts": dict(Counter(row["e1"].get("status") for row in evidence)),
        "e2_status_counts": dict(Counter(row["e2"].get("status") for row in evidence)),
        "e2_failure_reasons": dict(Counter(
            row["e2"].get("failure_reason") for row in evidence if row["e2"].get("status") != "PASS"
        )),
        "c8_record_status_counts": dict(c8_record_status_counts),
        "c8_parent_group_status_counts": dict(c8_group_status_counts),
        "c8_eligible_records": c8_eligible,
        "c8_evaluated_records": c8_evaluated,
        "c8_unverified_records": c8_record_status_counts.get("C8_UNVERIFIED", 0),
        "c8_blocked_records": c8_record_status_counts.get("C8_BLOCKED", 0),
        "c8_passed_records": c8_record_status_counts.get("C8_PASSED", 0),
        "runtime_seconds": time.perf_counter() - started,
        "chunks_sha256": sha256(chunks_path),
        "decisions_sha256": sha256(decisions_path),
        "source_evidence_sha256": sha256(evidence_path),
        "page_processing_sha256": sha256(pages_path),
        "query_accessed": False,
        "gold_accessed": False,
        "accuracy_available": False,
        "accuracy_unavailable_reason": "NO_PDF_VERIFIED_TEMPORAL_GOLD_FOR_THIS_FOLDER",
    }
    if args.source_ocr_fallback or args.ignore_source_cache:
        manifest["source_access"] = {"ocr_fallback": args.source_ocr_fallback, "ignore_saved_geometry": args.ignore_source_cache}
    if source_audit:
        source_path = args.output_dir / "source_access.jsonl"
        write_jsonl(source_path, source_audit)
        manifest["source_access_sha256"] = sha256(source_path)
    (args.output_dir / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8",
    )
    print(json.dumps(manifest, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
