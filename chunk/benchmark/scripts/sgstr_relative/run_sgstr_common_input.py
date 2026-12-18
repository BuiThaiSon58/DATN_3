#!/usr/bin/env python3
"""Run SG-STR source reconstruction on the exact shared C2 source packet."""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import sys
import time
from collections import Counter
from pathlib import Path


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
BENCH = ROOT / "chunk" / "benchmark"
PIPELINE = ROOT / "chunk" / "pipeline_v2"
LEGACY = ROOT / "data" / "gold" / "rq1" / "rq1c_audit" / "experiment" / "run_rq1c.py"
RELATIVE_RUNNER = HERE / "run_relative_sgstr.py"
sys.path.insert(0, str(ROOT))

from src.parsing.layout_parser import group_words_into_lines  # noqa: E402
from src.geometry.parsing.table_layout_parser import detect_financial_table  # noqa: E402
from src.schemas.models import OCRWord, PipelineConfig  # noqa: E402


def load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def read_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8-sig").splitlines() if line.strip()]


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


def raw_words(record: dict) -> list[OCRWord]:
    output = []
    for line_number, line in enumerate(record["source_evidence"]["ocr_lines"], 1):
        for word_number, token in enumerate(line["raw_words"], 1):
            box = token["bbox"]
            output.append(OCRWord(
                text=str(token["text"]),
                confidence=100.0,
                left=int(box["left"]),
                top=int(box["top"]),
                width=int(box["right"]) - int(box["left"]),
                height=int(box["bottom"]) - int(box["top"]),
                block_num=1,
                par_num=1,
                line_num=line_number,
                word_num=word_number,
                low_confidence=False,
            ))
    return output


def candidate_from_common(record: dict) -> dict:
    anchor = record["candidate_anchor"]
    values = [
        {
            "raw_value": value["raw_value"],
            "source_bbox": value["source_bbox"],
            "source_column_ordinal": value["source_column_ordinal"],
        }
        for value in anchor["ordered_values"]
    ]
    return {
        "chunk_id": record["chunk_id"],
        "document_id": None,
        "source_file": None,
        "source_location": {"page": 1, "bbox": anchor["row_bbox"]},
        "chunk_type": "table_row",
        "text": None,
        "context": {
            "row_label": anchor["row_label"],
            "code": anchor.get("row_code"),
            "raw_unit": anchor.get("raw_unit"),
            "source_bbox": anchor["row_bbox"],
            "values": values,
            "table_title": None,
        },
    }


def shared_e1_from_common(record: dict, candidate: dict, layout: object, lines: list) -> dict:
    """Materialize the shared upstream localization without method relocalization."""
    anchor = record["candidate_anchor"]
    row_box = anchor["row_bbox"]
    row_center_y = (row_box["top"] + row_box["bottom"]) / 2
    valid_regions = [region for region in layout.regions if region.is_valid]
    containing = [
        region for region in valid_regions
        if region.bbox.top <= row_center_y <= region.bbox.bottom
    ]
    selected_region = min(
        containing or valid_regions,
        key=lambda region: abs((region.bbox.top + region.bbox.bottom) / 2 - row_center_y),
        default=None,
    )
    row_line_index = min(
        range(len(lines)),
        key=lambda index: (
            abs(lines[index].center_y - row_center_y),
            abs(lines[index].left - row_box["left"]),
        ),
    )
    selected = {
        "line_index": row_line_index,
        "line_text": lines[row_line_index].text,
        "source_row_bbox": row_box,
        "source_row_label": anchor["row_label"],
        "source_values": [value["raw_value"] for value in anchor["ordered_values"]],
        "source_value_bboxes": [
            {
                "text": value["raw_value"],
                "confidence": 100.0,
                "left": value["source_bbox"]["left"],
                "top": value["source_bbox"]["top"],
                "width": value["source_bbox"]["right"] - value["source_bbox"]["left"],
                "height": value["source_bbox"]["bottom"] - value["source_bbox"]["top"],
                "block_num": 1,
                "par_num": 1,
                "line_num": 0,
                "word_num": index + 1,
                "low_confidence": False,
            }
            for index, value in enumerate(anchor["ordered_values"])
        ],
        "label_score": None,
        "value_score": None,
        "bbox_score": 1.0,
        "table_title_score": None,
        "total_score": None,
    }
    return {
        "status": "PASS",
        "failure_reason": None,
        "row_localized": True,
        "table_region_localized": selected_region is not None,
        "table_region_valid": selected_region is not None,
        "selected": selected,
        "top_candidates": [selected],
        "second_best_score": None,
        "table_region": selected_region.to_dict() if selected_region is not None else None,
        "localization_source": "SHARED_REPARSED_SOURCE_GEOMETRY",
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--input",
        type=Path,
        default=BENCH / "inputs" / "independent_method_comparison" / "common_source_input.jsonl",
    )
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()
    legacy = load_module("rq1c_common_input_legacy", LEGACY)
    relative = load_module("rq1c_common_input_relative", RELATIVE_RUNNER)
    legacy.self_check_constraints()
    config = PipelineConfig(table_allow_single_row=True)
    records = read_jsonl(args.input)
    evidence_rows = []
    started = time.perf_counter()
    for index, record in enumerate(records, 1):
        words = raw_words(record)
        page = record["source_evidence"]["page"]
        detail = record["source_evidence"]["document_reporting_context"]["reporting_period"]
        text = "\n".join(line["text"] for line in record["source_evidence"]["ocr_lines"])
        layout = detect_financial_table(
            text,
            words,
            int(page["width"]),
            page=1,
            page_height=int(page["height"]),
            inherited_statement_type=None,
            reporting_period_detail=detail,
            config=config,
        )
        lines = group_words_into_lines(words, config.line_y_tolerance_ratio)
        candidate = candidate_from_common(record)
        # Derive statement context from the same raw packet. Do not import the
        # parser label stored in the original chunk or C2 Stage 1 output.
        candidate["context"]["statement_type"] = layout.statement_type
        e1 = shared_e1_from_common(record, candidate, layout, lines)
        e2 = legacy.align_header_value_period(candidate, lines, int(page["width"]), e1)
        e2 = relative.enrich_relative_parent_evidence(
            e2,
            e1.get("table_region"),
            legacy,
            detail,
            layout.statement_type,
        )
        evidence_rows.append({
            "record_id": record["record_id"],
            "chunk_id": record["chunk_id"],
            "population": record["comparison_population"],
            "input_contract": "independent_temporal_method_input_v1",
            "e1": e1,
            "e2": e2,
        })
        if index % 50 == 0 or index == len(records):
            print(f"SGSTR_COMMON_INPUT {index}/{len(records)}", flush=True)

    args.output_dir.mkdir(parents=True, exist_ok=True)
    evidence_path = args.output_dir / "source_evidence.jsonl"
    write_jsonl(evidence_path, evidence_rows)
    manifest = {
        "schema_version": "sgstr_common_input_run_v1",
        "status": "SOURCE_RECONSTRUCTION_COMPLETE_NO_GOLD_ACCESS",
        "records": len(evidence_rows),
        "e1_status_counts": dict(Counter(row["e1"].get("status") for row in evidence_rows)),
        "e2_status_counts": dict(Counter(row["e2"].get("status") for row in evidence_rows)),
        "runtime_seconds": time.perf_counter() - started,
        "input_sha256": sha256(args.input),
        "source_evidence_sha256": sha256(evidence_path),
        "query_accessed": False,
        "gold_accessed": False,
        "initial_extracted_periods_accessed": False,
        "document_context_policy": "RELATIVE_EXPRESSIONS_ONLY",
        "localization_policy": "CONDITIONAL_ON_SHARED_REPARSED_SOURCE_GEOMETRY",
    }
    (args.output_dir / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8",
    )
    print(json.dumps(manifest, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
