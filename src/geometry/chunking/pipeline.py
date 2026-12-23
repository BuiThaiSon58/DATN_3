"""End-to-end orchestration for parsing, chunking, and filtering PDFs."""

from __future__ import annotations

import logging
import hashlib
from collections import Counter
from dataclasses import dataclass, replace
from pathlib import Path

from src.chunking.quality_filter import filter_chunks
from src.geometry.chunking.table_chunker import chunk_structured_rows, chunk_table
from src.chunking.text_chunker import chunk_page_text
from src.parsing.document_metadata import MetadataCatalog, load_document_metadata, resolve_document_metadata
from src.geometry.parsing.pdf_parser import parse_pdf_with_processing
from src.parsing.heading_parser import detect_statement_type
from src.parsing.header_footer import detect_repeated_page_margins
from src.parsing.layout_parser import group_words_into_lines
from src.geometry.parsing.table_layout_parser import detect_financial_table
from src.parsing.text_parser import find_repeated_margin_lines, remove_repeated_margin_lines
from src.geometry.schemas.models import Chunk, ChunkContext, Document, PipelineConfig, ProcessingError, document_id_from_path
from src.utils.io import write_jsonl

LOGGER = logging.getLogger(__name__)


@dataclass(frozen=True)
class PipelineStats:
    documents: int
    pages_total: int
    pages_parsed: int
    pages_failed: int
    native_text_pages: int
    pages_needing_ocr: int
    ocr_success: int
    ocr_failed: int
    ocr_words: int
    source_words: int
    native_geometry_words: int
    mean_ocr_confidence: float | None
    text_chunks: int
    table_chunks: int
    raw_chunks: int
    rejected: int
    clean_chunks: int
    native_chunks: int
    ocr_chunks: int
    detected_financial_tables: int
    structured_table_rows: int
    fallback_text_chunks: int
    rows_with_detected_periods: int
    rows_with_aligned_values: int
    low_layout_confidence_rows: int
    statement_types: Counter[str]
    rejection_reasons: Counter[str]


def _document(path: Path, source_file: str, identifier: str,
              metadata: MetadataCatalog) -> Document:
    values = resolve_document_metadata(metadata, identifier, source_file)
    return Document(
        identifier, source_file, values.company, values.reporting_period, values.scope,
        values.report_type, values.reporting_period_detail,
    )


def _document_identifiers(paths: list[Path], input_dir: Path) -> dict[Path, str]:
    """Disambiguate duplicate filename stems with a stable relative-path hash."""
    bases = [document_id_from_path(path) for path in paths]
    counts = Counter(bases)
    identifiers: dict[Path, str] = {}
    for path, base in zip(paths, bases, strict=True):
        if counts[base] == 1:
            identifiers[path] = base
            continue
        relative = path.relative_to(input_dir).as_posix()
        suffix = hashlib.sha256(relative.encode("utf-8")).hexdigest()[:8]
        identifiers[path] = f"{base}_{suffix}"
    return identifiers


def pdf_inputs(input_dir: Path) -> tuple[Path, list[Path]]:
    """Return the source root and deterministic PDF order."""
    if input_dir.is_file():
        pdf_paths = [input_dir] if input_dir.suffix.casefold() == ".pdf" else []
        source_root = input_dir.parent
    else:
        pdf_paths = sorted(
            (path for path in input_dir.rglob("*") if path.is_file() and path.suffix.casefold() == ".pdf"),
            key=lambda path: path.as_posix().casefold(),
        )
        source_root = input_dir
    return source_root, pdf_paths


def run_pipeline(input_dir: Path, output_dir: Path, config: PipelineConfig,
                 metadata_path: Path | None = None, *, page_loader=None, extra_rows=None) -> PipelineStats:
    """Process one PDF or all PDFs below a directory in deterministic order."""
    source_root, pdf_paths = pdf_inputs(input_dir)
    load_pages = page_loader or parse_pdf_with_processing
    metadata = load_document_metadata(metadata_path)
    chunks: list[Chunk] = []
    errors: list[ProcessingError] = []
    page_processing = []
    text_count = table_count = pages_parsed = 0
    detected_tables = structured_rows = rows_with_periods = aligned_rows = low_layout_rows = 0
    statement_types: Counter[str] = Counter()

    identifiers = _document_identifiers(pdf_paths, source_root)

    for path in pdf_paths:
        source_file = path.relative_to(source_root).as_posix()
        document = _document(path, source_file, identifiers[path], metadata)
        LOGGER.info("Parsing %s", path)
        pages, document_errors, document_processing = load_pages(
            path,
            document.document_id,
            source_file=source_file,
            config=config,
            ocr_cache_dir=output_dir / "ocr_cache",
        )
        errors.extend(document_errors)
        page_processing.extend(document_processing)
        pages_parsed += len(pages)
        repeated_lines = find_repeated_margin_lines([page.text for page in pages])
        page_lines = {
            page.page: (
                group_words_into_lines(page.source_words, config.line_y_tolerance_ratio),
                page.image_height or 1,
            )
            for page in pages if page.source_words
        }
        repeated_margin_lines = detect_repeated_page_margins(
            page_lines,
            header_top_ratio=config.header_top_ratio,
            footer_bottom_ratio=config.footer_bottom_ratio,
            repeated_min_pages=config.repeated_header_min_pages,
        )
        current_statement_type: str | None = None
        for page in pages:
            cleaned_text = remove_repeated_margin_lines(page.text, repeated_lines)
            layout_result = None
            if page.source_words:
                layout_result = detect_financial_table(
                    cleaned_text, page.source_words, page.image_width or 1,
                    page=page.page,
                    page_height=page.image_height,
                    inherited_statement_type=current_statement_type,
                    reporting_period_detail=document.reporting_period_detail,
                    repeated_margin_texts=repeated_margin_lines.get(page.page, set()),
                    config=config,
                )
                if layout_result.statement_type:
                    current_statement_type = layout_result.statement_type
                    statement_types[current_statement_type] += 1
                valid_regions = [region for region in layout_result.regions if region.is_valid]
                if valid_regions:
                    detected_tables += len(valid_regions)
                    rows_with_periods += len(layout_result.rows)
                structured_rows += len(layout_result.rows)
                aligned_rows += sum(bool(row.values) for row in layout_result.rows)
                low_layout_rows += layout_result.low_confidence_rows
            else:
                detected = detect_statement_type(cleaned_text)
                if detected:
                    current_statement_type = detected
                    statement_types[detected] += 1
            text_chunks = chunk_page_text(
                cleaned_text, document, page.page, config, page.text_source,
                current_statement_type,
            )
            chunks.extend(replace(chunk, context=ChunkContext(**vars(chunk.context))) for chunk in text_chunks)
            text_count += len(text_chunks)
            if config.enable_tables:
                table_index = 1
                if layout_result and layout_result.rows:
                    layout_chunks = chunk_structured_rows(
                        layout_result.rows, document, page.page, table_index, page.text_source,
                    )
                    chunks.extend(layout_chunks)
                    table_count += len(layout_chunks)
                    table_index += len(layout_chunks)
                for table in page.tables:
                    table_chunks = chunk_table(table, document, page.page, table_index, page.text_source)
                    chunks.extend(table_chunks)
                    table_count += len(table_chunks)
                    table_index += len(table_chunks)
                if extra_rows and page.text_source == "native" and config.ocr_enabled:
                    additional = extra_rows(path, document, page, layout_result, table_index,
                                            config, output_dir / "ocr_cache")
                    chunks.extend(additional)
                    table_count += len(additional)

    clean, rejected, reasons = filter_chunks(chunks, config.min_chars)
    output_dir.mkdir(parents=True, exist_ok=True)
    write_jsonl(output_dir / "chunks_raw.jsonl", (chunk.to_dict() for chunk in chunks))
    write_jsonl(output_dir / "chunks_clean.jsonl", (chunk.to_dict() for chunk in clean))
    write_jsonl(output_dir / "rejected_chunks.jsonl", rejected)
    write_jsonl(output_dir / "processing_errors.jsonl", (error.to_dict() for error in errors))
    write_jsonl(output_dir / "page_processing.jsonl", (record.to_dict() for record in page_processing))
    pages_failed = sum(error.stage == "page_parse" for error in errors)
    confidence_values = [record.mean_ocr_confidence for record in page_processing
                         if record.mean_ocr_confidence is not None]
    stats = PipelineStats(
        documents=len(pdf_paths), pages_total=len(page_processing) + pages_failed,
        pages_parsed=pages_parsed, pages_failed=pages_failed,
        native_text_pages=sum(record.native_text_usable for record in page_processing),
        pages_needing_ocr=sum(not record.native_text_usable for record in page_processing),
        ocr_success=sum(record.ocr_status == "SUCCESS" for record in page_processing),
        ocr_failed=sum(record.ocr_status == "FAILED" for record in page_processing),
        ocr_words=sum(record.ocr_words for record in page_processing),
        source_words=sum(record.source_words for record in page_processing),
        native_geometry_words=sum(
            record.source_words for record in page_processing
            if record.geometry_source == "native"
        ),
        mean_ocr_confidence=(sum(confidence_values) / len(confidence_values) if confidence_values else None),
        text_chunks=text_count, table_chunks=table_count, raw_chunks=len(chunks),
        rejected=len(rejected), clean_chunks=len(clean),
        native_chunks=sum(chunk.text_source == "native" for chunk in clean),
        ocr_chunks=sum(chunk.text_source == "ocr" for chunk in clean),
        detected_financial_tables=detected_tables,
        structured_table_rows=structured_rows,
        fallback_text_chunks=text_count,
        rows_with_detected_periods=rows_with_periods,
        rows_with_aligned_values=aligned_rows,
        low_layout_confidence_rows=low_layout_rows,
        statement_types=statement_types,
        rejection_reasons=reasons,
    )
    log_stats(stats)
    return stats


def log_stats(stats: PipelineStats) -> None:
    """Log the requested pipeline audit summary."""
    LOGGER.info("Documents: %d", stats.documents)
    LOGGER.info("Pages total: %d", stats.pages_total)
    LOGGER.info("Pages parsed: %d", stats.pages_parsed)
    LOGGER.info("Pages failed: %d", stats.pages_failed)
    LOGGER.info("Native-text pages: %d", stats.native_text_pages)
    LOGGER.info("Pages needing OCR: %d", stats.pages_needing_ocr)
    LOGGER.info("OCR success: %d", stats.ocr_success)
    LOGGER.info("OCR failed: %d", stats.ocr_failed)
    LOGGER.info("OCR words: %d", stats.ocr_words)
    LOGGER.info("Source geometry words: %d", stats.source_words)
    LOGGER.info("Native geometry words: %d", stats.native_geometry_words)
    LOGGER.info("Mean OCR confidence: %s", f"{stats.mean_ocr_confidence:.2f}" if stats.mean_ocr_confidence is not None else "n/a")
    LOGGER.info("Text chunks: %d", stats.text_chunks)
    LOGGER.info("Table chunks: %d", stats.table_chunks)
    LOGGER.info("Raw chunks: %d", stats.raw_chunks)
    LOGGER.info("Rejected chunks: %d", stats.rejected)
    LOGGER.info("Clean chunks: %d", stats.clean_chunks)
    LOGGER.info("Text source:")
    LOGGER.info("  native chunks: %d", stats.native_chunks)
    LOGGER.info("  ocr chunks: %d", stats.ocr_chunks)
    LOGGER.info("Detected financial tables: %d", stats.detected_financial_tables)
    LOGGER.info("Structured table rows: %d", stats.structured_table_rows)
    LOGGER.info("Fallback text chunks: %d", stats.fallback_text_chunks)
    LOGGER.info("Statement types:")
    for statement_type, count in sorted(stats.statement_types.items()):
        LOGGER.info("  %s: %d", statement_type, count)
    LOGGER.info("Rows with detected periods: %d", stats.rows_with_detected_periods)
    LOGGER.info("Rows with aligned numeric values: %d", stats.rows_with_aligned_values)
    LOGGER.info("Rows rejected due to low layout confidence: %d", stats.low_layout_confidence_rows)
    LOGGER.info("Rejection distribution:")
    for reason, count in sorted(stats.rejection_reasons.items()):
        LOGGER.info("  %s: %d", reason, count)
