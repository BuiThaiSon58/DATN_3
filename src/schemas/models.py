"""Typed data exchanged between pipeline stages."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Literal


TextSource = Literal["native", "ocr"]
OcrStatus = Literal["NOT_REQUIRED", "SUCCESS", "FAILED", "SKIPPED"]


@dataclass(frozen=True)
class Provenance:
    """Document-level provenance hints; these are never gold annotations."""

    company: str | None = None
    reporting_period: str | None = None
    scope: str | None = None
    report_type: str | None = None
    source_file: str | None = None

    @classmethod
    def from_dict(cls, value: dict[str, Any] | None) -> "Provenance":
        value = value or {}
        return cls(
            company=value.get("company"),
            reporting_period=value.get("reporting_period"),
            scope=value.get("scope"),
            report_type=value.get("report_type", value.get("document_type")),
            source_file=value.get("source_file"),
        )

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class DocumentMetadata:
    company: str | None = None
    reporting_period: str | None = None
    scope: str | None = None
    report_type: str | None = None
    reporting_period_detail: dict[str, Any] | None = None

    @classmethod
    def from_dict(cls, value: dict[str, Any] | None) -> "DocumentMetadata":
        value = value or {}
        return cls(
            company=value.get("company"),
            reporting_period=value.get("reporting_period"),
            scope=value.get("scope"),
            report_type=value.get("report_type", value.get("document_type")),
            reporting_period_detail=value.get("reporting_period_detail"),
        )

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class EvidencePeriod:
    """Canonical temporal meaning of one evidence-specific period mention."""

    type: Literal["POINT_IN_TIME", "RANGE", "YEAR", "UNKNOWN"]
    label: str | None = None
    date: str | None = None
    start: str | None = None
    end: str | None = None
    raw_text: str | None = None
    role: str | None = None
    source: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {key: value for key, value in asdict(self).items() if value is not None}

    @classmethod
    def from_dict(cls, value: dict[str, Any]) -> "EvidencePeriod":
        return cls(**{name: value.get(name) for name in cls.__dataclass_fields__})


@dataclass(frozen=True)
class ReportingPeriodDetail:
    """Canonical document-level reporting period, separate from evidence periods."""

    label: str
    type: Literal["QUARTER", "HALF_YEAR", "YEAR", "UNKNOWN"]
    year: int | None = None
    quarter: int | None = None
    start: str | None = None
    end: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {key: value for key, value in asdict(self).items() if value is not None}


@dataclass(frozen=True)
class Document:
    document_id: str
    file: str
    company: str | None = None
    reporting_period: str | None = None
    scope: str | None = None
    report_type: str | None = None
    reporting_period_detail: dict[str, Any] | None = None

    @property
    def metadata(self) -> DocumentMetadata:
        return DocumentMetadata(
            company=self.company,
            reporting_period=self.reporting_period,
            scope=self.scope,
            report_type=self.report_type,
            reporting_period_detail=self.reporting_period_detail,
        )


@dataclass(frozen=True)
class ParsedTable:
    rows: tuple[tuple[str, ...], ...]
    title: str | None = None
    unit: str | None = None
    section: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {"rows": [list(row) for row in self.rows], "title": self.title,
                "unit": self.unit, "section": self.section}


@dataclass(frozen=True)
class OCRWord:
    text: str
    confidence: float
    left: int
    top: int
    width: int
    height: int
    block_num: int
    par_num: int
    line_num: int
    word_num: int
    low_confidence: bool = False

    @property
    def right(self) -> int:
        return self.left + self.width

    @property
    def bottom(self) -> int:
        return self.top + self.height

    @property
    def center_x(self) -> float:
        return self.left + self.width / 2

    @property
    def center_y(self) -> float:
        return self.top + self.height / 2

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, value: dict[str, Any]) -> "OCRWord":
        return cls(
            text=str(value["text"]), confidence=float(value["confidence"]),
            left=int(value["left"]), top=int(value["top"]), width=int(value["width"]),
            height=int(value["height"]), block_num=int(value["block_num"]),
            par_num=int(value["par_num"]), line_num=int(value["line_num"]),
            word_num=int(value["word_num"]),
            low_confidence=bool(value.get("low_confidence", False)),
        )


@dataclass
class OCRPageResult:
    text: str
    words: list[OCRWord]
    width: int
    height: int
    source: TextSource
    mean_confidence: float | None
    original_orientation: int | None = None
    applied_rotation: int = 0
    orientation_corrected: bool = False
    orientation_method: str = "disabled"
    orientation_confidence: float | None = None
    orientation_candidates: dict[str, float] = field(default_factory=dict)


@dataclass(frozen=True)
class PageData:
    document_id: str
    page: int
    text: str
    tables: tuple[ParsedTable, ...] = ()
    text_source: TextSource = "native"
    ocr_words: tuple[OCRWord, ...] = ()
    image_width: int | None = None
    image_height: int | None = None
    mean_ocr_confidence: float | None = None
    original_orientation: int | None = None
    applied_rotation: int = 0
    orientation_corrected: bool = False
    orientation_method: str = "not_required"
    orientation_confidence: float | None = None

    def to_dict(self) -> dict[str, Any]:
        return {"document_id": self.document_id, "page": self.page,
                "text_source": self.text_source, "text": self.text,
                "tables": [table.to_dict() for table in self.tables],
                "ocr_words": [word.to_dict() for word in self.ocr_words],
                "image_width": self.image_width, "image_height": self.image_height,
                "mean_ocr_confidence": self.mean_ocr_confidence,
                "original_orientation": self.original_orientation,
                "applied_rotation": self.applied_rotation,
                "orientation_corrected": self.orientation_corrected,
                "orientation_method": self.orientation_method,
                "orientation_confidence": self.orientation_confidence}


@dataclass(frozen=True)
class PageProcessingRecord:
    document_id: str
    source_file: str
    page: int
    native_text_chars: int
    native_text_usable: bool
    used_ocr: bool
    ocr_status: OcrStatus
    ocr_text_chars: int
    selected_text_source: TextSource
    ocr_words: int = 0
    mean_ocr_confidence: float | None = None
    native_word_count: int = 0
    native_alpha_ratio: float = 0.0
    native_alnum_ratio: float = 0.0
    native_printable_ratio: float = 0.0
    native_numeric_ratio: float = 0.0
    original_orientation: int | None = None
    applied_rotation: int = 0
    orientation_corrected: bool = False
    orientation_method: str = "not_required"
    orientation_confidence: float | None = None
    orientation_candidates: dict[str, float] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class ChunkContext:
    section: str | None = None
    table_title: str | None = None
    row_label: str | None = None
    column_headers: tuple[str, ...] = ()
    evidence_periods: tuple[dict[str, Any], ...] = ()
    unit: str | None = None
    statement_type: str | None = None
    code: str | None = None
    note_reference: str | None = None
    raw_unit: str | None = None
    normalized_unit: str | None = None
    unit_source: str | None = None
    unit_scope: str | None = None
    layout_confidence: float | None = None
    geometry_confidence: float | None = None
    structure_confidence: float | None = None
    geometry_score: float | None = None
    structure_score: float | None = None
    table_quality_score: float | None = None
    structured_table_validated: bool | None = None
    source_bbox: dict[str, int] | None = None
    values: tuple[dict[str, Any], ...] = ()
    multi_row_header: bool = False
    multi_row_header_status: str = "NOT_DETECTED"
    header_depth: int = 1
    header_groups: tuple[dict[str, Any], ...] = ()
    composite_headers: tuple[dict[str, Any], ...] = ()

    def to_dict(self) -> dict[str, Any]:
        return {"section": self.section, "table_title": self.table_title,
                "row_label": self.row_label, "column_headers": list(self.column_headers),
                "evidence_periods": [dict(period) for period in self.evidence_periods],
                "unit": self.unit, "statement_type": self.statement_type,
                "code": self.code, "note_reference": self.note_reference,
                "raw_unit": self.raw_unit, "normalized_unit": self.normalized_unit,
                "unit_source": self.unit_source, "unit_scope": self.unit_scope,
                "layout_confidence": self.layout_confidence,
                "geometry_confidence": self.geometry_confidence,
                "structure_confidence": self.structure_confidence,
                "geometry_score": self.geometry_score,
                "structure_score": self.structure_score,
                "table_quality_score": self.table_quality_score,
                "structured_table_validated": self.structured_table_validated,
                "source_bbox": dict(self.source_bbox) if self.source_bbox else None,
                "values": [dict(value) for value in self.values],
                "multi_row_header": self.multi_row_header,
                "multi_row_header_status": self.multi_row_header_status,
                "header_depth": self.header_depth,
                "header_groups": [dict(group) for group in self.header_groups],
                "composite_headers": [dict(header) for header in self.composite_headers]}


@dataclass(frozen=True)
class Chunk:
    chunk_id: str
    document_id: str
    text: str
    page: int
    provenance: Provenance | None = None
    chunk_type: Literal["text", "table_row"] = "text"
    source_file: str | None = None
    text_source: TextSource = "native"
    context: ChunkContext = field(default_factory=ChunkContext)
    document_metadata: DocumentMetadata = field(default_factory=DocumentMetadata)

    def to_dict(self) -> dict[str, Any]:
        return {
            "chunk_id": self.chunk_id, "document_id": self.document_id,
            "source_file": self.source_file or (self.provenance.source_file if self.provenance else None),
            "page": self.page, "chunk_type": self.chunk_type,
            "text_source": self.text_source, "text": self.text,
            "context": self.context.to_dict(), "document_metadata": self.document_metadata.to_dict(),
        }

    @classmethod
    def from_dict(cls, value: dict[str, Any]) -> "Chunk":
        context = value.get("context") or {}
        return cls(
            chunk_id=value["chunk_id"], document_id=value["document_id"],
            source_file=value.get("source_file"), page=int(value["page"]),
            chunk_type=value.get("chunk_type", "text"),
            text_source=value.get("text_source", "native"), text=value.get("text", ""),
            context=ChunkContext(
                section=context.get("section"), table_title=context.get("table_title"),
                row_label=context.get("row_label"),
                column_headers=tuple(context.get("column_headers") or ()),
                evidence_periods=tuple(context.get("evidence_periods") or ()), unit=context.get("unit"),
                statement_type=context.get("statement_type"), code=context.get("code"),
                note_reference=context.get("note_reference"), raw_unit=context.get("raw_unit"),
                normalized_unit=context.get("normalized_unit"),
                unit_source=context.get("unit_source"), unit_scope=context.get("unit_scope"),
                layout_confidence=context.get("layout_confidence"),
                geometry_confidence=context.get("geometry_confidence"),
                structure_confidence=context.get("structure_confidence"),
                geometry_score=context.get("geometry_score"),
                structure_score=context.get("structure_score"),
                table_quality_score=context.get("table_quality_score"),
                structured_table_validated=context.get("structured_table_validated"),
                source_bbox=context.get("source_bbox"),
                values=tuple(context.get("values") or ()),
                multi_row_header=bool(context.get("multi_row_header", False)),
                multi_row_header_status=str(context.get("multi_row_header_status") or "NOT_DETECTED"),
                header_depth=int(context.get("header_depth") or 1),
                header_groups=tuple(context.get("header_groups") or ()),
                composite_headers=tuple(context.get("composite_headers") or ()),
            ),
            document_metadata=DocumentMetadata.from_dict(value.get("document_metadata")),
        )


@dataclass(frozen=True)
class ProcessingError:
    document: str
    page: int | None
    exception_type: str
    message: str
    stage: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class PipelineConfig:
    min_chars: int = 80
    target_chars: int = 600
    max_chars: int = 1200
    enable_tables: bool = True
    ocr_enabled: bool = True
    ocr_dpi: int = 300
    ocr_languages: tuple[str, ...] = ("vie", "eng")
    native_min_chars: int = 50
    native_min_alpha_ratio: float = 0.10
    native_min_alnum_ratio: float = 0.35
    force_ocr: bool = False
    tesseract_cmd: str | None = None
    tessdata_dir: str | None = None
    tesseract_psm: int = 6
    tesseract_oem: int = 3
    preserve_interword_spaces: bool = True
    ocr_keep_word_boxes: bool = True
    ocr_keep_confidence: bool = True
    ocr_grayscale: bool = True
    ocr_autorotate: bool = True
    orientation_osd_min_confidence: float = 5.0
    orientation_fallback_max_dimension: int = 1400
    orientation_fallback_min_score: float = 0.35
    orientation_fallback_min_margin: float = 0.10
    orientation_fallback_psm: int = 11
    orientation_corrected_page_psm: int = 4
    ocr_deskew: bool = False
    ocr_thresholding: bool = False
    ocr_min_word_confidence: float = 20.0
    preserve_financial_symbols: bool = True
    line_y_tolerance_ratio: float = 0.5
    min_layout_confidence: float = 0.55
    table_min_structured_rows: int = 2
    table_column_x_tolerance_ratio: float = 0.025
    table_header_alignment_tolerance_ratio: float = 0.04
    table_min_numeric_columns: int = 2
    table_min_structure_score: float = 0.75
    table_allow_single_row: bool = False
    header_top_ratio: float = 0.15
    footer_bottom_ratio: float = 0.90
    repeated_header_min_pages: int = 3
    row_merge_y_tolerance_ratio: float = 0.5

    def __post_init__(self) -> None:
        if not 0 < self.min_chars <= self.target_chars <= self.max_chars:
            raise ValueError("Expected 0 < min_chars <= target_chars <= max_chars")
        if not 150 <= self.ocr_dpi <= 600:
            raise ValueError("ocr_dpi must be between 150 and 600")
        if not self.ocr_languages or any(not language.strip() for language in self.ocr_languages):
            raise ValueError("ocr_languages must contain at least one non-empty language code")
        if self.native_min_chars < 1:
            raise ValueError("native_min_chars must be positive")
        if not 0.0 <= self.native_min_alpha_ratio <= 1.0:
            raise ValueError("native_min_alpha_ratio must be between 0 and 1")
        if not 0.0 <= self.native_min_alnum_ratio <= 1.0:
            raise ValueError("native_min_alnum_ratio must be between 0 and 1")
        if self.tesseract_psm not in range(14) or self.tesseract_oem not in range(4):
            raise ValueError("Invalid Tesseract PSM/OEM")
        if not 0.0 <= self.ocr_min_word_confidence <= 100.0:
            raise ValueError("ocr_min_word_confidence must be between 0 and 100")
        if self.orientation_osd_min_confidence < 0:
            raise ValueError("orientation_osd_min_confidence must be non-negative")
        if self.orientation_fallback_max_dimension < 300:
            raise ValueError("orientation_fallback_max_dimension must be >= 300")
        if not 0 <= self.orientation_fallback_min_score <= 1:
            raise ValueError("orientation_fallback_min_score must be between 0 and 1")
        if not 0 <= self.orientation_fallback_min_margin <= 1:
            raise ValueError("orientation_fallback_min_margin must be between 0 and 1")
        if self.orientation_fallback_psm not in range(14):
            raise ValueError("invalid orientation_fallback_psm")
        if self.orientation_corrected_page_psm not in range(14):
            raise ValueError("invalid orientation_corrected_page_psm")
        if self.line_y_tolerance_ratio <= 0:
            raise ValueError("line_y_tolerance_ratio must be positive")
        if not 0.0 <= self.min_layout_confidence <= 1.0:
            raise ValueError("min_layout_confidence must be between 0 and 1")
        if self.table_min_structured_rows < 2:
            raise ValueError("table_min_structured_rows must be >= 2")
        if self.table_column_x_tolerance_ratio <= 0 or self.table_header_alignment_tolerance_ratio <= 0:
            raise ValueError("table column tolerances must be positive")
        if self.table_min_numeric_columns < 2:
            raise ValueError("table_min_numeric_columns must be >= 2")
        if not 0.0 <= self.table_min_structure_score <= 1.0:
            raise ValueError("table_min_structure_score must be between 0 and 1")
        if not 0 < self.header_top_ratio < self.footer_bottom_ratio < 1:
            raise ValueError("invalid header/footer ratios")
        if self.repeated_header_min_pages < 2:
            raise ValueError("repeated_header_min_pages must be >= 2")
        if self.row_merge_y_tolerance_ratio <= 0:
            raise ValueError("row_merge_y_tolerance_ratio must be positive")


def document_id_from_path(path: Path) -> str:
    """Create a stable, filesystem-safe identifier from a PDF filename."""
    import re

    identifier = re.sub(r"[^0-9A-Za-z_-]+", "_", path.stem).strip("_")
    return identifier or "document"
