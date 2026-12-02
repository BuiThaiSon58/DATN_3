#!/usr/bin/env python3
"""Reparse the 68 PDF-verified relative-header table pages.

The output uses the unchanged RQ1c-compatible table_row schema.  It is an
experimental supplement and never overwrites canonical chunking artifacts.
Relative temporal phrases remain UNKNOWN here; SG-STR owns their resolution.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
BENCH = ROOT / "chunk" / "benchmark"
PIPELINE = ROOT / "chunk" / "pipeline_v2"
sys.path.insert(0, str(PIPELINE))

from src.chunking.table_chunker import chunk_structured_rows  # noqa: E402
from src.parsing.document_metadata import load_document_metadata  # noqa: E402
from src.parsing.pdf_parser import native_words_from_page  # noqa: E402
from src.parsing.table_layout_parser import detect_financial_table  # noqa: E402
from src.schemas.models import Document, OCRWord, PipelineConfig  # noqa: E402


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


def load_cached_page(cache_root: Path, split: str, document_id: str, page_number: int) -> dict | None:
    cache_dir = cache_root / split / "ocr_cache" / document_id
    matches = sorted(cache_dir.glob(f"p{page_number:04d}_*.json")) if cache_dir.exists() else []
    if not matches:
        return None
    if len(matches) > 1:
        raise RuntimeError(f"Ambiguous OCR cache for {document_id} p{page_number}: {matches}")
    return json.loads(matches[0].read_text(encoding="utf-8"))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--chunking-root", type=Path, default=BENCH / "chunking")
    args = parser.parse_args()

    verification = [
        row for row in read_jsonl(BENCH / "audit_temporal_headers" / "page_table_verification.jsonl")
        if row.get("has_true_table") is True
    ]
    if len(verification) != 68:
        raise RuntimeError(f"Expected 68 PDF-verified table pages, found {len(verification)}")

    split_rows = read_jsonl(BENCH / "source" / "pdf_split_manifest.jsonl")
    pdf_index = {
        Path(row["relative_path"]).stem: (row["dataset_split"], ROOT / row["relative_path"])
        for row in split_rows
    }
    metadata = load_document_metadata(BENCH / "source" / "chunking_metadata.json")
    old_chunks = read_jsonl(args.chunking_root / "chunks_clean.jsonl")
    inherited_by_page: dict[tuple[str, int], str] = {}
    for chunk in old_chunks:
        statement = (chunk.get("context") or {}).get("statement_type")
        if statement:
            inherited_by_page[(chunk["document_id"], int(chunk["page"]))] = statement

    # The 68-page population is PDF-verified as containing real tables. Some
    # note tables contain exactly one data row, so the generic corpus-wide
    # two-row anti-false-positive guard is not appropriate inside this audited
    # whitelist. All geometry and header/value checks remain active.
    config = PipelineConfig(table_allow_single_row=True)
    chunks: list[dict] = []
    page_results: list[dict] = []
    for index, item in enumerate(sorted(verification, key=lambda row: (row["document_id"], row["page"])), 1):
        document_id = item["document_id"]
        page_number = int(item["page"])
        split, pdf_path = pdf_index[document_id]
        if not pdf_path.exists():
            raise FileNotFoundError(pdf_path)
        source_file = pdf_path.name
        document_metadata = metadata.find(document_id, source_file)
        if document_metadata is None or document_metadata.reporting_period_detail is None:
            raise RuntimeError(f"Missing verified reporting period for {document_id}")
        document = Document(
            document_id=document_id,
            file=source_file,
            company=document_metadata.company,
            reporting_period=document_metadata.reporting_period,
            scope=document_metadata.scope,
            report_type=document_metadata.report_type,
            reporting_period_detail=document_metadata.reporting_period_detail,
        )

        cached = load_cached_page(args.chunking_root, split, document_id, page_number)
        if cached is not None:
            text = str(cached.get("text") or "")
            words = [OCRWord.from_dict(row) for row in cached.get("words") or []]
            width = int(cached["width"])
            height = int(cached["height"])
            text_source = "ocr"
            geometry_source = "OCR_CACHE"
        else:
            import pymupdf

            with pymupdf.open(pdf_path) as pdf:
                page = pdf.load_page(page_number - 1)
                text = page.get_text("text")
                native_words, width, height = native_words_from_page(page, 250)
            words = list(native_words)
            text_source = "native"
            geometry_source = "NATIVE_PDF_TEXT"

        layout = detect_financial_table(
            text,
            words,
            width,
            page=page_number,
            page_height=height,
            inherited_statement_type=inherited_by_page.get((document_id, page_number)),
            reporting_period_detail=document_metadata.reporting_period_detail,
            config=config,
        )
        page_chunks = chunk_structured_rows(
            layout.rows,
            document,
            page_number,
            start_index=1,
            text_source=text_source,
        )
        serialized = [chunk.to_dict() for chunk in page_chunks]
        chunks.extend(serialized)
        relative_regions = [
            region for region in layout.regions
            if any(header.relative_semantic for header in region.header_candidates)
        ]
        page_results.append({
            "document_id": document_id,
            "source_file": source_file,
            "page": page_number,
            "dataset_split": split,
            "geometry_source": geometry_source,
            "reporting_period": document_metadata.reporting_period,
            "reporting_period_detail": document_metadata.reporting_period_detail,
            "statement_type": layout.statement_type,
            "regions_total": len(layout.regions),
            "regions_valid": sum(region.is_valid for region in layout.regions),
            "relative_regions": len(relative_regions),
            "relative_regions_valid": sum(region.is_valid for region in relative_regions),
            "rows_emitted": len(serialized),
            "relative_headers": [
                header.to_dict()
                for region in relative_regions
                for header in region.header_candidates
                if header.relative_semantic
            ],
            "rejection_reasons": sorted({
                reason for region in layout.regions if not region.is_valid
                for reason in region.rejection_reasons
            }),
            "status": "ROWS_EMITTED" if serialized else "NO_ROWS_EMITTED",
        })
        print(f"REPARSE_PAGE {index}/68 {document_id} p{page_number} rows={len(serialized)}", flush=True)

    chunk_ids = [row["chunk_id"] for row in chunks]
    duplicates = [item for item, count in Counter(chunk_ids).items() if count > 1]
    if duplicates:
        raise RuntimeError(f"Duplicate reparsed chunk IDs: {duplicates[:10]}")
    if any("value_index" in json.dumps(row, ensure_ascii=False) for row in chunks):
        raise RuntimeError("value_index is forbidden in the RQ1c-compatible reparse")

    args.output_dir.mkdir(parents=True, exist_ok=True)
    chunks_path = args.output_dir / "reparsed_table_chunks.jsonl"
    pages_path = args.output_dir / "page_reparse_results.jsonl"
    write_jsonl(chunks_path, chunks)
    write_jsonl(pages_path, page_results)
    manifest = {
        "schema_version": "rq1c_relative_header_reparse_v1",
        "status": "EXPERIMENTAL_REPARSE_COMPLETE",
        "verified_pages_input": 68,
        "pages_with_rows": sum(row["rows_emitted"] > 0 for row in page_results),
        "pages_without_rows": sum(row["rows_emitted"] == 0 for row in page_results),
        "rows_emitted": len(chunks),
        "split_page_counts": dict(Counter(row["dataset_split"] for row in page_results)),
        "source_mode_counts": dict(Counter(row["geometry_source"] for row in page_results)),
        "schema_policy": "UNCHANGED_RQ1C_TABLE_ROW_FIELDS",
        "temporal_extraction_policy": "RQ1A_EXPLICIT_ONLY_UNKNOWN_FOR_UNRESOLVED_RELATIVE_HEADERS",
        "value_index_used": False,
        "gold_accessed": False,
        "relative_period_resolution": "DEFERRED_TO_SGSTR",
        "chunks_sha256": sha256(chunks_path),
        "page_results_sha256": sha256(pages_path),
    }
    (args.output_dir / "reparse_manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8",
    )
    print(json.dumps(manifest, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
