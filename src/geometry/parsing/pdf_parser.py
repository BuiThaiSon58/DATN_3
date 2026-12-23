"""Fault-tolerant native-text extraction with page-level OCR fallback."""

from __future__ import annotations

import logging
from collections.abc import Callable
from dataclasses import dataclass, replace
from pathlib import Path

from src.parsing.ocr import ocr_page
from src.schemas.models import OCRPageResult as SharedOCRPageResult
from src.parsing.table_parser import parse_raw_table
from src.parsing.text_quality import is_text_usable, normalize_extracted_text, text_quality_metrics
from src.geometry.schemas.models import (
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
    geometry_source: str = "none"
    error: Exception | None = None


def native_words_from_page(page: object, dpi: int) -> tuple[tuple[OCRWord, ...], int, int]:
    """Return native PDF words in the same render-pixel coordinate space as OCR.

    PyMuPDF exposes word boxes in PDF points.  The table detector uses only
    geometry, so the fork scales those boxes to the configured OCR DPI and
    applies the page rotation matrix before publishing them.
    """
    import pymupdf as fitz

    scale = dpi / 72.0
    page_rect = page.rect
    rotation_matrix = page.rotation_matrix
    words: list[OCRWord] = []
    for item in page.get_text("words", sort=True):
        if len(item) < 8:
            continue
        x0, y0, x1, y1, text, block_num, line_num, word_num = item[:8]
        text = str(text).strip()
        if not text:
            continue
        rect = fitz.Rect(float(x0), float(y0), float(x1), float(y1)) * rotation_matrix
        left = max(0, int(round(rect.x0 * scale)))
        top = max(0, int(round(rect.y0 * scale)))
        right = max(left + 1, int(round(rect.x1 * scale)))
        bottom = max(top + 1, int(round(rect.y1 * scale)))
        words.append(OCRWord(
            text=text, confidence=100.0,
            left=left, top=top, width=right - left, height=bottom - top,
            block_num=int(block_num), par_num=0, line_num=int(line_num),
            word_num=int(word_num), low_confidence=False,
        ))
    width = max(1, int(round(page_rect.width * scale)))
    height = max(1, int(round(page_rect.height * scale)))
    return tuple(words), width, height


def select_page_text(
    native_text: str,
    config: PipelineConfig,
    ocr_provider: Callable[[], OCRPageResult | SharedOCRPageResult | str],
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
        if isinstance(provided, (OCRPageResult, SharedOCRPageResult)):
            ocr_text = normalize_extracted_text(provided.text)
            return PageTextSelection(
                ocr_text, "ocr", False, True, "SUCCESS", len(ocr_text),
                tuple(provided.words), provided.width, provided.height,
                provided.mean_confidence, provided.original_orientation,
                provided.applied_rotation, provided.orientation_corrected,
                provided.orientation_method, provided.orientation_confidence,
                dict(provided.orientation_candidates), "ocr",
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

                def provide_ocr() -> SharedOCRPageResult:
                    return ocr_page(
                        page,
                        document_id=document_id,
                        page_number=page_number,
                        config=config,
                        cache_dir=ocr_cache_dir,
                    ).page_result

                selection = select_page_text(native_text, config, provide_ocr)
                if selection.native_usable:
                    try:
                        native_words, native_width, native_height = native_words_from_page(
                            page, config.ocr_dpi,
                        )
                        selection = replace(
                            selection, words=native_words,
                            image_width=native_width, image_height=native_height,
                            mean_confidence=None, geometry_source="native",
                        )
                    except Exception as exc:
                        errors.append(ProcessingError(
                            source_file, page_number, type(exc).__name__,
                            f"Native geometry: {exc}", "native_geometry",
                        ))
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
                    document_id=document_id, page=page_number, text=selection.text,
                    tables=tuple(tables), text_source=selection.text_source,
                    source_words=selection.words,
                    geometry_source=selection.geometry_source,
                    image_width=selection.image_width, image_height=selection.image_height,
                    mean_ocr_confidence=selection.mean_confidence,
                    original_orientation=selection.original_orientation,
                    applied_rotation=selection.applied_rotation,
                    orientation_corrected=selection.orientation_corrected,
                    orientation_method=selection.orientation_method,
                    orientation_confidence=selection.orientation_confidence,
                ))
                processing.append(PageProcessingRecord(
                    document_id=document_id, source_file=source_file, page=page_number,
                    native_text_chars=len(normalize_extracted_text(native_text)),
                    native_text_usable=selection.native_usable,
                    used_ocr=selection.used_ocr, ocr_status=selection.ocr_status,
                    ocr_text_chars=selection.ocr_text_chars,
                    selected_text_source=selection.text_source,
                    source_words=len(selection.words),
                    geometry_source=selection.geometry_source,
                    ocr_words=(len(selection.words) if selection.geometry_source == "ocr" else 0),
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
