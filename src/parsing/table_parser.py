"""Convert raw pdfplumber cell grids into normalized tables."""

from __future__ import annotations

import re
from collections.abc import Sequence

from src.parsing.text_parser import normalize_line
from src.schemas.models import ParsedTable


UNIT_RE = re.compile(r"(?i)(?:đơn\s*vị|unit)\s*[:：]\s*([^\n]+)")


def _cell(value: object | None) -> str:
    return normalize_line(str(value).replace("\n", " ")) if value is not None else ""


def normalize_raw_table(raw_table: Sequence[Sequence[object | None]] | None) -> tuple[tuple[str, ...], ...]:
    """Normalize cells, pad ragged rows, and discard entirely blank rows/columns."""
    if not raw_table:
        return ()
    rows = [[_cell(cell) for cell in row] for row in raw_table]
    rows = [row for row in rows if any(row)]
    if not rows:
        return ()
    width = max(len(row) for row in rows)
    rows = [row + [""] * (width - len(row)) for row in rows]
    keep_columns = [index for index in range(width) if any(row[index] for row in rows)]
    return tuple(tuple(row[index] for index in keep_columns) for row in rows)


def infer_table_context(page_text: str, rows: tuple[tuple[str, ...], ...]) -> tuple[str | None, str | None]:
    """Infer a nearby title and explicitly printed unit without inventing metadata."""
    unit_match = UNIT_RE.search(page_text)
    unit = unit_match.group(1).strip(" .") if unit_match else None
    lines = [normalize_line(line) for line in page_text.splitlines() if normalize_line(line)]
    first_cells = {cell for cell in (rows[0] if rows else ()) if len(cell) > 2}
    first_index = next((i for i, line in enumerate(lines) if any(cell in line for cell in first_cells)), len(lines))
    candidates = [line for line in lines[max(0, first_index - 5):first_index]
                  if not UNIT_RE.search(line) and not re.fullmatch(r"\d+", line)]
    title = candidates[-1] if candidates else None
    return title, unit


def parse_raw_table(raw_table: Sequence[Sequence[object | None]] | None, page_text: str) -> ParsedTable | None:
    """Build a ParsedTable from a raw cell matrix; return None for empty grids."""
    rows = normalize_raw_table(raw_table)
    if len(rows) < 2 or len(rows[0]) < 2:
        return None
    title, unit = infer_table_context(page_text, rows)
    return ParsedTable(rows=rows, title=title, unit=unit, section=title)

