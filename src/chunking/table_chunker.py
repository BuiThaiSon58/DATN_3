"""Header-preserving row chunks for financial tables."""

from __future__ import annotations

from src.schemas.models import Chunk, ChunkContext, Document, ParsedTable, TextSource
from src.chunking.text_chunker import make_chunk_id
from src.parsing.table_layout_parser import StructuredTableRow
from src.parsing.period_parser import normalize_period_header
from src.parsing.evidence_period_parser import evidence_period_from_label


def _deduplicate_headers(headers: tuple[str, ...]) -> tuple[str, ...]:
    result: list[str] = []
    for index, header in enumerate(headers):
        value = header or ("Chỉ tiêu" if index == 0 else f"Cột {index + 1}")
        if value in result:
            value = f"{value} ({index + 1})"
        result.append(value)
    return tuple(result)


def chunk_table(
    table: ParsedTable, document: Document, page: int, start_index: int = 1,
    text_source: TextSource = "native",
) -> list[Chunk]:
    """Create one contextualized chunk per non-empty data row."""
    if len(table.rows) < 2:
        return []
    headers = _deduplicate_headers(table.rows[0])
    chunks: list[Chunk] = []
    for row in table.rows[1:]:
        padded = row + ("",) * (len(headers) - len(row))
        row_label = padded[0].strip()
        values = [(headers[i], padded[i].strip()) for i in range(1, len(headers)) if padded[i].strip()]
        if not row_label or not values:
            continue
        prefix = [part.rstrip(".") + "." for part in (table.title, f"Đơn vị: {table.unit}" if table.unit else None) if part]
        if row_label:
            prefix.append(f"{headers[0]}: {row_label}.")
        prefix.extend(f"{header}: {value}." for header, value in values)
        text = "\n".join(prefix)
        evidence_periods = tuple(
            evidence_period_from_label(
                normalized, raw_text=header, role="TABLE_PERIOD",
                source="TABLE_COLUMN_HEADER",
            ).to_dict()
            for header in headers[1:]
            if (normalized := normalize_period_header(header)) is not None
        )
        index = start_index + len(chunks)
        chunks.append(Chunk(
            chunk_id=make_chunk_id(document.document_id, page, "table_row", index),
            document_id=document.document_id, source_file=document.file, page=page,
            chunk_type="table_row", text_source=text_source, text=text,
            context=ChunkContext(section=table.section, table_title=table.title,
                                 row_label=row_label or None, column_headers=headers[1:],
                                 evidence_periods=evidence_periods, unit=table.unit,
                                 raw_unit=table.unit, normalized_unit=table.unit,
                                 unit_source="TABLE_METADATA", unit_scope="TABLE"),
            document_metadata=document.metadata,
        ))
    return chunks


def chunk_structured_rows(
    rows: tuple[StructuredTableRow, ...] | list[StructuredTableRow],
    document: Document,
    page: int,
    start_index: int = 1,
    text_source: TextSource = "ocr",
) -> list[Chunk]:
    """Create table chunks only from rows with confident period/value alignment."""
    chunks: list[Chunk] = []
    for offset, row in enumerate(rows):
        value_text = " | ".join(f"{value.raw_period}: {value.raw_value}" for value in row.values)
        text = f"{row.row_label} | {value_text}"
        chunks.append(Chunk(
            chunk_id=make_chunk_id(document.document_id, page, "table_row", start_index + offset),
            document_id=document.document_id, source_file=document.file, page=page,
            chunk_type="table_row", text_source=text_source, text=text,
            context=ChunkContext(
                section=row.statement_type, statement_type=row.statement_type,
                table_title=row.table_title, row_label=row.row_label,
                code=row.code, note_reference=row.note_reference,
                column_headers=tuple(value.period_label or "" for value in row.values),
                evidence_periods=tuple(value.period.to_dict() for value in row.values),
                unit=row.normalized_unit or row.raw_unit,
                raw_unit=row.raw_unit, normalized_unit=row.normalized_unit,
                unit_source=row.unit_source,
                unit_scope=row.unit_scope,
                layout_confidence=row.layout_confidence,
                geometry_confidence=row.geometry_confidence,
                structure_confidence=row.structure_confidence,
                geometry_score=row.geometry_confidence,
                structure_score=row.structure_confidence,
                table_quality_score=row.table_quality_score,
                structured_table_validated=True,
                source_bbox=row.source_bbox,
                values=tuple(value.to_dict() for value in row.values),
                multi_row_header=row.multi_row_header,
                multi_row_header_status=row.multi_row_header_status,
                header_depth=row.header_depth,
                header_groups=row.header_groups,
                composite_headers=row.composite_headers,
            ),
            document_metadata=document.metadata,
        ))
    return chunks
