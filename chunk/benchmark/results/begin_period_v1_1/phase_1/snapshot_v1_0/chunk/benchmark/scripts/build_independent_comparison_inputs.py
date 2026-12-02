#!/usr/bin/env python3
"""Build leakage-controlled shared inputs for SG-STR and C2 comparison.

The builder starts from the RQ1c-compatible rows emitted by the independent
relative-header reparse.  It exposes the same raw source packet to both
methods: row/value geometry, raw OCR tokens, and verified document-level
reporting context.  It never copies parser-derived value periods, normalized
column headers, Gold, queries, or either method's predictions.
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
from collections import Counter
from pathlib import Path
from typing import Any


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
BENCH = ROOT / "chunk" / "benchmark"
BUILD_BENCHMARK = BENCH / "scripts" / "build_benchmark.py"


def load_builder_helpers():
    spec = importlib.util.spec_from_file_location("independent_input_helpers", BUILD_BENCHMARK)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load {BUILD_BENCHMARK}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    return [
        json.loads(line)
        for line in path.read_text(encoding="utf-8-sig").splitlines()
        if line.strip()
    ]


def write_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        "".join(json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n" for row in rows),
        encoding="utf-8",
    )


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def load_geometry(
    helpers: Any,
    split: str,
    document_id: str,
    page: int,
    pdf_path: Path,
) -> tuple[dict[str, Any], str]:
    cache_dir = BENCH / "chunking" / split / "ocr_cache" / document_id
    matches = sorted(cache_dir.glob(f"p{page:04d}_*.json")) if cache_dir.exists() else []
    if len(matches) > 1:
        raise RuntimeError(f"Ambiguous OCR cache for {document_id} p{page}: {matches}")
    if matches:
        return json.loads(matches[0].read_text(encoding="utf-8")), "OCR_CACHE"
    return helpers.native_page_geometry(pdf_path, page), "NATIVE_PDF_TEXT"


def normalized_document_context(chunk: dict[str, Any]) -> dict[str, Any]:
    detail = (chunk.get("document_metadata") or {}).get("reporting_period_detail") or {}
    required = {"label", "type", "start", "end", "year"}
    if not required <= set(detail):
        raise ValueError(f"{chunk['chunk_id']}: incomplete reporting_period_detail")
    return {
        "reporting_period": {
            "label": str(detail["label"]),
            "type": str(detail["type"]),
            "start": str(detail["start"]),
            "end": str(detail["end"]),
            "year": int(detail["year"]),
        },
        "provenance": "VERIFIED_DOCUMENT_METADATA_BEFORE_METHOD_INFERENCE",
        "allowed_use": "RESOLVE_SOURCE_VISIBLE_RELATIVE_TEMPORAL_EXPRESSIONS_ONLY",
    }


def assert_no_leakage(record: dict[str, Any]) -> None:
    forbidden = {
        "evidence_periods", "period", "period_label", "column_headers",
        "raw_temporal_header", "header_groups", "composite_headers",
        "gold", "gold_provenance", "query", "query_period", "sgstr_output",
        "predicted_source_period_keys", "final_period_keys",
    }

    def walk(value: Any) -> None:
        if isinstance(value, dict):
            overlap = forbidden & set(value)
            if overlap:
                raise RuntimeError(f"Forbidden inference fields leaked: {sorted(overlap)}")
            for nested in value.values():
                walk(nested)
        elif isinstance(value, list):
            for nested in value:
                walk(nested)

    walk(record)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=BENCH / "inputs" / "independent_method_comparison",
    )
    args = parser.parse_args()
    helpers = load_builder_helpers()

    chunks = sorted(
        read_jsonl(BENCH / "reparse_relative_headers" / "reparsed_table_chunks.jsonl"),
        key=lambda item: item["chunk_id"],
    )
    split_rows = read_jsonl(BENCH / "source" / "pdf_split_manifest.jsonl")
    pdf_index = {
        Path(row["relative_path"]).stem: (row["dataset_split"], ROOT / row["relative_path"])
        for row in split_rows
    }
    if len(chunks) != 435:
        raise RuntimeError(f"Expected 435 independent reparsed rows, found {len(chunks)}")

    page_cache: dict[tuple[str, int], tuple[dict[str, Any], str]] = {}
    common_rows: list[dict[str, Any]] = []
    stage1_rows: list[dict[str, Any]] = []
    stage2_rows: list[dict[str, Any]] = []
    registry: list[dict[str, Any]] = []

    for offset, chunk in enumerate(chunks, 100001):
        record_id = f"R{offset:06d}"
        chunk_id = chunk["chunk_id"]
        document_id = chunk["document_id"]
        page_number = int(chunk["page"])
        split, pdf_path = pdf_index[document_id]
        if split != "test":
            raise RuntimeError(f"{chunk_id}: relative-header comparison row is not held-out test")
        key = (document_id, page_number)
        if key not in page_cache:
            page_cache[key] = load_geometry(helpers, split, document_id, page_number, pdf_path)
        geometry, geometry_source = page_cache[key]
        context = chunk["context"]
        row_bbox = helpers.bbox_from_ltrb(context["source_bbox"])
        ordered_values = []
        for value_index, value in enumerate(context["values"]):
            source_bbox = helpers.bbox_from_ltrb(value["source_bbox"])
            ordered_values.append({
                "value_index": value_index,
                "source_column_ordinal": int(value.get("source_column_ordinal", value_index)),
                "raw_value": str(value["raw_value"]),
                "source_bbox": source_bbox,
            })

        page_width = max(
            int(geometry["width"]), row_bbox["right"],
            *(value["source_bbox"]["right"] for value in ordered_values),
        )
        page_height = max(
            int(geometry["height"]), row_bbox["bottom"],
            *(value["source_bbox"]["bottom"] for value in ordered_values),
        )
        # SG-STR's table detector receives the complete raw page geometry.
        # Preserve the same source population here. C2 may select a smaller
        # prompt view internally, but that selector is part of C2 rather than
        # an upstream information advantage or loss.
        evidence_window = {
            "left": 0,
            "top": 0,
            "right": page_width,
            "bottom": page_height,
        }
        ocr_lines = helpers.group_ocr_lines(geometry.get("words") or [], evidence_window)
        if not ocr_lines:
            raise RuntimeError(f"{chunk_id}: no OCR evidence in shared window")
        evidence_window = {
            "left": min(evidence_window["left"], *(line["bbox"]["left"] for line in ocr_lines)),
            "top": min(evidence_window["top"], *(line["bbox"]["top"] for line in ocr_lines)),
            "right": max(evidence_window["right"], *(line["bbox"]["right"] for line in ocr_lines)),
            "bottom": max(evidence_window["bottom"], *(line["bbox"]["bottom"] for line in ocr_lines)),
        }
        source_evidence = {
            "localization_mode": "SHARED_REPARSED_SOURCE_GEOMETRY",
            "geometry_source": geometry_source,
            "page": {
                "width": page_width,
                "height": page_height,
                "coordinate_system": "RENDER_PIXELS_TOP_LEFT_ORIGIN",
            },
            "evidence_window_bbox": evidence_window,
            "document_reporting_context": normalized_document_context(chunk),
            "ocr_lines": ocr_lines,
        }
        anchor = {
            "row_label": str(context["row_label"]),
            "row_code": context.get("code"),
            "raw_unit": context.get("raw_unit"),
            "row_bbox": row_bbox,
            "ordered_values": ordered_values,
        }
        shared_control = {
            "record_id": record_id,
            "chunk_id": chunk_id,
            "benchmark_status": "DEVELOPMENT_AUDIT_EXPOSED_NO_GOLD",
            "comparison_population": "INDEPENDENT_RELATIVE_HEADER_ROWS",
            "candidate_anchor": anchor,
            "source_evidence": source_evidence,
        }
        constraints = {
            "map_every_value_exactly_once": True,
            "require_unique_numeric_column": True,
            "require_source_evidence_ids": True,
            "allowed_period_types": ["POINT_IN_TIME", "RANGE"],
            "allow_abstain": True,
            "do_not_use_query_period": True,
            "document_context_policy": "RELATIVE_EXPRESSIONS_ONLY",
        }
        common = {
            "schema_version": "independent_temporal_method_input_v1",
            "task": "VERIFY_AND_RECOVER_VALUE_PERIODS",
            **shared_control,
            "recovery_constraints": constraints,
        }
        assert_no_leakage(common)
        common_rows.append(common)
        stage1_rows.append({
            "schema_version": "qwen_stage1_input_v2",
            "task": "CLASSIFY_REPORT_CONTEXT",
            **shared_control,
            "output_contract": {
                "statement_type": [
                    "BALANCE_SHEET", "INCOME_STATEMENT", "CASH_FLOW_STATEMENT",
                    "NOTES", "OTHER", "UNKNOWN",
                ],
                "allow_abstain": True,
                "require_evidence_token_ids": True,
            },
        })
        for value in ordered_values:
            stage2_rows.append({
                "schema_version": "qwen_stage2_input_v2",
                "task": "RECOVER_TARGET_VALUE_PERIOD",
                "target_value_index": value["value_index"],
                **shared_control,
                "stage1_result_ref": {
                    "record_id": record_id,
                    "required_at_runtime": True,
                },
                "recovery_constraints": constraints,
                "output_contract": {
                    "required_fields": [
                        "target_value_index", "source_column_ordinal", "parent_header",
                        "child_header", "canonical_period", "evidence_token_ids",
                    ],
                    "allow_abstain": True,
                },
            })
        registry.append({
            "record_id": record_id,
            "chunk_id": chunk_id,
            "document_id": document_id,
            "page": page_number,
            "dataset_split": split,
        })

    record_ids = [row["record_id"] for row in common_rows]
    chunk_ids = [row["chunk_id"] for row in common_rows]
    if len(record_ids) != len(set(record_ids)) or len(chunk_ids) != len(set(chunk_ids)):
        raise RuntimeError("Comparison registry contains duplicate identifiers")

    output = args.output_dir
    common_path = output / "common_source_input.jsonl"
    stage1_path = output / "c2_stage1_input.jsonl"
    stage2_path = output / "c2_stage2_input.jsonl"
    registry_path = output / "record_registry.jsonl"
    write_jsonl(common_path, common_rows)
    write_jsonl(stage1_path, stage1_rows)
    write_jsonl(stage2_path, stage2_rows)
    write_jsonl(registry_path, registry)
    manifest = {
        "schema_version": "independent_method_comparison_manifest_v1",
        "status": "INPUTS_READY_NO_METHOD_INFERENCE_RUN",
        "comparison_design": "CONDITIONAL_ON_SHARED_SOURCE_LOCALIZATION_AND_DOCUMENT_CONTEXT",
        "records": len(common_rows),
        "values": len(stage2_rows),
        "value_count_distribution": dict(Counter(len(row["candidate_anchor"]["ordered_values"]) for row in common_rows)),
        "split_counts": dict(Counter(row["benchmark_status"] for row in common_rows)),
        "source_pdf_split": "test",
        "evaluation_independence": "NOT_HELD_OUT_AFTER_71_PAGE_SOURCE_AUDIT_AND_RULE_DEVELOPMENT",
        "leakage_policy": {
            "gold_accessed": False,
            "query_accessed": False,
            "parser_value_periods_exposed": False,
            "normalized_temporal_headers_exposed": False,
            "method_predictions_exposed": False,
            "shared_document_reporting_context_exposed": True,
            "document_context_scope": "RELATIVE_EXPRESSIONS_ONLY",
        },
        "sha256": {
            "common_source_input": sha256(common_path),
            "c2_stage1_input": sha256(stage1_path),
            "c2_stage2_input": sha256(stage2_path),
            "record_registry": sha256(registry_path),
        },
    }
    (output / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8",
    )
    print(json.dumps(manifest, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
