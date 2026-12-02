"""Fault-tolerant native-text extraction with page-level OCR fallback."""

from __future__ import annotations

import logging
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from src.parsing.ocr import ocr_page
from src.parsing.table_parser import parse_raw_table
from src.parsing.text_quality import is_text_usable, normalize_extracted_text, text_quality_metrics
from src.schemas.models import (
    OCRPageResult, OCRWord, OcrStatus, PageData, PageProcessingRecord, PipelineConfig,
    ProcessingError, TextSource,
)

LOGGER = logging.getLogger(__name__)


@dataclass(frozen=True)
class PageTextSelection:
    text: str
    text_source: TextSource
    native_usable: bool
    used_ocr: bool
    ocr_status: OcrStatus
    ocr_text_chars: int
    words: tuple[OCRWord, ...] = ()
    image_width: int | None = None
    image_height: int | None = None
    mean_confidence: float | None = None
    original_orientation: int | None = None
    applied_rotation: int = 0
    orientation_corrected: bool = False
    orientation_method: str = "not_required"
    orientation_confidence: float | None = None
    orientation_candidates: dict[str, float] | None = None
    error: Exception | None = None


def select_page_text(
    native_text: str,
    config: PipelineConfig,
    ocr_provider: Callable[[], OCRPageResult | str],
) -> PageTextSelection:
    """Select native text when usable; otherwise invoke the OCR provider once."""
    native_text = normalize_extracted_text(native_text)
    usable = is_text_usable(native_text, config)
    if usable:
        return PageTextSelection(native_text, "native", True, False, "NOT_REQUIRED", 0)
    if not config.ocr_enabled:
        return PageTextSelection(native_text, "native", False, False, "SKIPPED", 0)
    try:
        provided = ocr_provider()
        if isinstance(provided, OCRPageResult):
            ocr_text = normalize_extracted_text(provided.text)
            return PageTextSelection(
                ocr_text, "ocr", False, True, "SUCCESS", len(ocr_text),
                tuple(provided.words), provided.width, provided.height,
                provided.mean_confidence, provided.original_orientation,
                provided.applied_rotation, provided.orientation_corrected,
                provided.orientation_method, provided.orientation_confidence,
                dict(provided.orientation_candidates),
            )
        ocr_text = normalize_extracted_text(provided)
        return PageTextSelection(ocr_text, "ocr", False, True, "SUCCESS", len(ocr_text))
    except Exception as exc:
        return PageTextSelection(
            native_text, "native", False, True, "FAILED", 0, error=exc,
        )


def parse_pdf_with_processing(
    path: Path,
    document_id: str,
    *,
    source_file: str | None = None,
    config: PipelineConfig | None = None,
    ocr_cache_dir: Path | None = None,
) -> tuple[list[PageData], list[ProcessingError], list[PageProcessingRecord]]:
    """Extract all readable pages plus OCR decisions and recoverable errors."""
    config = config or PipelineConfig()
    source_file = source_file or path.name
    pages: list[PageData] = []
    errors: list[ProcessingError] = []
    processing: list[PageProcessingRecord] = []
    try:
        import pymupdf as fitz
        document = fitz.open(path)
    except Exception as exc:
        return [], [ProcessingError(path.name, None, type(exc).__name__, str(exc), "pdf_open")], []

    plumber_document = None
    if config.enable_tables:
        try:
            import pdfplumber
            plumber_document = pdfplumber.open(path)
        except Exception as exc:
            errors.append(ProcessingError(path.name, None, type(exc).__name__, f"Table parser: {exc}", "table"))

    try:
        for index in range(document.page_count):
            page_number = index + 1
            try:
                page = document.load_page(index)
                native_text = page.get_text("text")
                native_metrics = text_quality_metrics(native_text)

                def provide_ocr() -> OCRPageResult:
                    return ocr_page(
                        page,
                        document_id=document_id,
                        page_number=page_number,
                        config=config,
                        cache_dir=ocr_cache_dir,
                    ).page_result

                selection = select_page_text(native_text, config, provide_ocr)
                LOGGER.info(
                    "native_text_quality: page=%d chars=%d words=%d alpha=%.3f alnum=%.3f printable=%.3f numeric=%.3f usable=%s used_ocr=%s source=%s",
                    page_number, native_metrics["char_count"], native_metrics["word_count"],
                    native_metrics["alpha_ratio"], native_metrics["alnum_ratio"],
                    native_metrics["printable_ratio"], native_metrics["numeric_ratio"],
                    selection.native_usable, selection.used_ocr, selection.text_source,
                )
                if selection.error is not None:
                    errors.append(ProcessingError(
                        source_file, page_number, type(selection.error).__name__,
                        str(selection.error), "ocr",
                    ))
                tables = []
                if plumber_document is not None and index < len(plumber_document.pages):
                    try:
                        for raw_table in plumber_document.pages[index].extract_tables() or []:
                            parsed = parse_raw_table(raw_table, selection.text)
                            if parsed is not None:
                                tables.append(parsed)
                    except Exception as exc:
                        errors.append(ProcessingError(
                            source_file, page_number, type(exc).__name__, f"Table parser: {exc}", "table",
                        ))
                pages.append(PageData(
                    document_id, page_number, selection.text, tuple(tables), selection.text_source,
                    selection.words, selection.image_width, selection.image_height,
                    selection.mean_confidence,
                    selection.original_orientation, selection.applied_rotation,
                    selection.orientation_corrected, selection.orientation_method,
                    selection.orientation_confidence,
                ))
                processing.append(PageProcessingRecord(
                    document_id=document_id, source_file=source_file, page=page_number,
                    native_text_chars=len(normalize_extracted_text(native_text)),
                    native_text_usable=selection.native_usable,
                    used_ocr=selection.used_ocr, ocr_status=selection.ocr_status,
                    ocr_text_chars=selection.ocr_text_chars,
                    selected_text_source=selection.text_source,
                    ocr_words=len(selection.words),
                    mean_ocr_confidence=selection.mean_confidence,
                    native_word_count=int(native_metrics["word_count"]),
                    native_alpha_ratio=float(native_metrics["alpha_ratio"]),
                    native_alnum_ratio=float(native_metrics["alnum_ratio"]),
                    native_printable_ratio=float(native_metrics["printable_ratio"]),
                    native_numeric_ratio=float(native_metrics["numeric_ratio"]),
                    original_orientation=selection.original_orientation,
                    applied_rotation=selection.applied_rotation,
                    orientation_corrected=selection.orientation_corrected,
                    orientation_method=selection.orientation_method,
                    orientation_confidence=selection.orientation_confidence,
                    orientation_candidates=selection.orientation_candidates or {},
                ))
            except Exception as exc:
                LOGGER.exception("Could not parse %s page %d", path.name, page_number)
                errors.append(ProcessingError(source_file, page_number, type(exc).__name__, str(exc), "page_parse"))
    finally:
        document.close()
        if plumber_document is not None:
            plumber_document.close()
    return pages, errors, processing


def parse_pdf(
    path: Path, document_id: str, enable_tables: bool = True,
) -> tuple[list[PageData], list[ProcessingError]]:
    """Backward-compatible native-only parser API."""
    pages, errors, _ = parse_pdf_with_processing(
        path, document_id, config=PipelineConfig(enable_tables=enable_tables, ocr_enabled=False),
    )
    return pages, errors
