#!/usr/bin/env python3
"""Run the exact RQ1c E1/E2/C8/C7 implementation on benchmark chunks."""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))

from _input_paths import benchmark_input_path

from common import ROOT, adapt_chunk, eligibility_errors, load_rq1c, read_jsonl


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def write_jsonl(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n" for row in rows), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--split", choices=("dev", "test", "all"), default="dev")
    parser.add_argument("--allow-held-out", action="store_true")
    parser.add_argument(
        "--record-id",
        action="append",
        default=[],
        help="Optional repeatable record selector for a technical smoke run.",
    )
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()
    if args.split in {"test", "all"} and not args.allow_held_out:
        parser.error("held-out execution requires --allow-held-out")
    rq1c = load_rq1c()
    rq1c.self_check_constraints()
    bench = ROOT / "chunk" / "benchmark"
    registry_rows = read_jsonl(bench / "data/development/source" / "benchmark_records.jsonl")
    if args.split != "all":
        registry_rows = [row for row in registry_rows if row.get("dataset_split") == args.split]
    if args.record_id:
        requested = set(args.record_id)
        registry_rows = [row for row in registry_rows if row.get("record_id") in requested]
        missing = requested - {row.get("record_id") for row in registry_rows}
        if missing:
            raise RuntimeError(f"Requested record IDs are absent from split {args.split}: {sorted(missing)}")
    registry = {row["chunk_id"]: row for row in registry_rows}
    chunks = {
        row["chunk_id"]: row
        for row in read_jsonl(bench / "data/development/chunks" / "chunks_clean.jsonl")
        if row.get("chunk_id") in registry
    }
    if set(chunks) != set(registry):
        raise RuntimeError("Registry/chunk population mismatch")
    candidates = {chunk_id: adapt_chunk(chunk) for chunk_id, chunk in chunks.items()}
    ineligible = {chunk_id: eligibility_errors(candidate) for chunk_id, candidate in candidates.items() if eligibility_errors(candidate)}
    if ineligible:
        raise RuntimeError(f"Registered benchmark contains ineligible chunks: {ineligible}")

    import pymupdf
    import config as repo_config
    from src.parsing.layout_parser import group_words_into_lines
    from src.parsing.ocr import ocr_page
    from src.parsing.table_layout_parser import detect_financial_table
    from src.schemas.models import PipelineConfig

    config = PipelineConfig(
        ocr_enabled=True,
        ocr_dpi=repo_config.OCR_DPI,
        ocr_languages=repo_config.OCR_LANGUAGES,
        tesseract_cmd=repo_config.TESSERACT_CMD,
        tessdata_dir=str(repo_config.TESSDATA_DIR),
    )
    grouped = defaultdict(list)
    for chunk_id, candidate in candidates.items():
        registry_row = registry[chunk_id]
        pdf_path = benchmark_input_path(ROOT, registry_row["benchmark_pdf_path"])
        page = int(candidate["source_location"]["page"])
        grouped[(pdf_path, page)].append((chunk_id, candidate))

    evidence_rows = []
    decisions = []
    page_errors = []
    started = time.perf_counter()
    for index, ((pdf_path, page_number), items) in enumerate(sorted(grouped.items(), key=lambda item: (str(item[0][0]), item[0][1])), 1):
        try:
            with pymupdf.open(pdf_path) as document:
                page = document.load_page(page_number - 1)
                page_result = ocr_page(
                    page,
                    document_id=items[0][1]["document_id"],
                    page_number=page_number,
                    config=config,
                    cache_dir=None,
                ).page_result
            lines = group_words_into_lines(page_result.words, config.line_y_tolerance_ratio)
            layout = detect_financial_table(
                page_result.text, page_result.words, page_result.width,
                page=page_number, page_height=page_result.height, config=config,
            )
            for chunk_id, candidate in items:
                e1 = rq1c.locate_source_row(candidate, lines, layout)
                e1_record = {
                    "chunk_id": chunk_id,
                    "source_file": candidate["source_file"],
                    "source_page": page_number,
                    "pdf_sha256": sha256(pdf_path),
                    "candidate_row_label": candidate["context"].get("row_label"),
                    "candidate_values": [value.get("raw_value") for value in candidate["context"].get("values") or []],
                    "candidate_bbox": candidate["source_location"].get("bbox"),
                    "ocr_page_width": page_result.width,
                    "ocr_page_height": page_result.height,
                    **e1,
                }
                e2 = rq1c.align_header_value_period(candidate, lines, page_result.width, e1_record)
                e2_record = {
                    "chunk_id": chunk_id,
                    "source_file": candidate["source_file"],
                    "source_page": page_number,
                    "original_evidence_periods": candidate["context"].get("evidence_periods") or [],
                    **e2,
                }
                decision = rq1c.make_final_decision(candidate, e1_record, e2_record)
                decision.update({"record_id": registry[chunk_id]["record_id"], "schema_version": "sgstr_exact_rq1c_v1"})
                evidence_rows.append({"record_id": registry[chunk_id]["record_id"], "chunk_id": chunk_id, "e1": e1_record, "e2": e2_record})
                decisions.append(decision)
        except Exception as error:
            page_errors.append({"pdf": str(pdf_path), "page": page_number, "error_type": type(error).__name__, "error": str(error)})
        print(f"SGSTR_EXACT_PAGE {index}/{len(grouped)} {pdf_path.name} p{page_number}", flush=True)
    if page_errors:
        raise RuntimeError(f"Page processing failed: {page_errors}")
    decisions.sort(key=lambda row: row["record_id"])
    evidence_rows.sort(key=lambda row: row["record_id"])
    context_fields = (
        "table_title",
        "statement_type",
        "row_label",
        "values",
        "column_headers",
        "evidence_periods",
        "source_bbox",
        "unit",
    )
    input_contract_counts = {
        field: sum(
            (candidate.get("context") or {}).get(field) not in (None, "", [], {})
            for candidate in candidates.values()
        )
        for field in context_fields
    }
    args.output_dir.mkdir(parents=True, exist_ok=True)
    write_jsonl(args.output_dir / "source_evidence.jsonl", evidence_rows)
    write_jsonl(args.output_dir / "decisions.jsonl", decisions)
    manifest = {
        "status": "INFERENCE_COMPLETE_BEFORE_GOLD_ACCESS",
        "implementation": "DIRECT_IMPORT_OF_RQ1C_LEGACY_FUNCTIONS",
        "legacy_runner_path": str(Path(rq1c.__file__).relative_to(ROOT)),
        "legacy_runner_sha256": sha256(Path(rq1c.__file__)),
        "split": args.split,
        "selected_record_ids": sorted(args.record_id),
        "records": len(decisions),
        "pages": len(grouped),
        "input_contract_counts": input_contract_counts,
        "decision_counts": dict(Counter(row["decision"] for row in decisions)),
        "runtime_seconds": time.perf_counter() - started,
        "source_evidence_sha256": sha256(args.output_dir / "source_evidence.jsonl"),
        "decisions_sha256": sha256(args.output_dir / "decisions.jsonl"),
        "gold_opened": False,
    }
    (args.output_dir / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(manifest, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
