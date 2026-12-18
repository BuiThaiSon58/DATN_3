"""Structured row extraction exclusively from validated table regions."""

from __future__ import annotations

import re
from dataclasses import dataclass

from src.parsing.heading_parser import Heading, detect_heading
from src.parsing.layout_parser import OCRLine, group_words_into_lines
from src.geometry.parsing.period_parser import PeriodHeader
from src.parsing.evidence_period_parser import evidence_period_from_table_header
from src.geometry.parsing.table_region_detector import (
    RegionRowCandidate, TableRegion, _candidate_for_line, detect_table_regions,
)
from src.parsing.unit_parser import UnitInfo, detect_unit
from src.geometry.schemas.models import EvidencePeriod, OCRWord, PipelineConfig


@dataclass(frozen=True)
class StructuredValue:
    period: EvidencePeriod
    raw_value: str
    source_bbox: dict[str, int]
    source_column_ordinal: int
    raw_temporal_header: str
    child_header_bbox: dict[str, int] | None
    parent_header: str | None = None
    parent_header_bbox: dict[str, int] | None = None

    @property
    def period_label(self) -> str | None:
        return self.period.label

    @property
    def raw_period(self) -> str | None:
        return self.period.raw_text

    def to_dict(self) -> dict[str, object]:
        return {
            "period": self.period.to_dict(),
            "period_label": self.period.label,
            "raw_value": self.raw_value,
            "source_bbox": self.source_bbox,
            "source_column_ordinal": self.source_column_ordinal,
            "raw_temporal_header": self.raw_temporal_header,
            "child_header_bbox": self.child_header_bbox,
            "parent_header": self.parent_header,
            "parent_header_bbox": self.parent_header_bbox,
        }


@dataclass(frozen=True)
class StructuredTableRow:
    row_label: str
    code: str | None
    note_reference: str | None
    values: tuple[StructuredValue, ...]
    statement_type: str | None
    table_title: str | None
    raw_unit: str | None
    normalized_unit: str | None
    geometry_confidence: float
    structure_confidence: float
    table_quality_score: float
    source_bbox: dict[str, int]
    raw_text: str
    unit_source: str | None = None
    unit_scope: str | None = None
    multi_row_header: bool = False
    multi_row_header_status: str = "NOT_DETECTED"
    header_depth: int = 1
    header_groups: tuple[dict[str, object], ...] = ()
    composite_headers: tuple[dict[str, object], ...] = ()

    @property
    def layout_confidence(self) -> float:
        """Backward-compatible alias; this is not provenance confidence."""
        return self.table_quality_score

    def to_dict(self) -> dict[str, object]:
        return {
            "row_label": self.row_label, "code": self.code,
            "note_reference": self.note_reference,
            "values": [value.to_dict() for value in self.values],
            "statement_type": self.statement_type, "table_title": self.table_title,
            "raw_unit": self.raw_unit, "normalized_unit": self.normalized_unit,
            "unit_source": self.unit_source, "unit_scope": self.unit_scope,
            "geometry_score": self.geometry_confidence,
            "structure_score": self.structure_confidence,
            "geometry_confidence": self.geometry_confidence,
            "structure_confidence": self.structure_confidence,
            "table_quality_score": self.table_quality_score,
            "source_bbox": self.source_bbox,
            "raw_text": self.raw_text,
            "multi_row_header": self.multi_row_header,
            "multi_row_header_status": self.multi_row_header_status,
            "header_depth": self.header_depth,
            "header_groups": list(self.header_groups),
            "composite_headers": list(self.composite_headers),
        }


@dataclass(frozen=True)
class TableLayoutResult:
    statement_type: str | None
    table_title: str | None
    unit: UnitInfo | None
    headers: tuple[PeriodHeader, ...]
    rows: tuple[StructuredTableRow, ...]
    low_confidence_rows: int
    regions: tuple[TableRegion, ...] = ()

    def to_debug_dict(self) -> dict[str, object]:
        return {
            "statement_type": self.statement_type,
            "table_title": self.table_title,
            "unit": ({"raw": self.unit.raw, "normalized": self.unit.normalized,
                      "source": self.unit.source, "scope": self.unit.scope} if self.unit else None),
            "detected_headers": [header.to_dict() for header in self.headers],
            "detected_rows": [row.to_dict() for row in self.rows],
            "low_confidence_rows": self.low_confidence_rows,
            "regions": [region.to_dict() for region in self.regions],
        }


def _find_heading(lines: list[OCRLine], page_height: int | None) -> Heading | None:
    top_limit = page_height * 0.4 if page_height else None
    for index, line in enumerate(lines):
        if top_limit is not None and line.top > top_limit:
            break
        if top_limit is None and index >= 12:
            break
        heading = detect_heading(line.text)
        if heading:
            return heading
    return None


def _references_from_candidate(
    candidate: RegionRowCandidate, code_columns: list[float], page_width: int,
) -> tuple[str | None, str | None]:
    def normalize_note_reference(text: str | None) -> str | None:
        if text is None:
            return None
        upper = text.upper()
        if upper == "VLI":
            return "VI.1"
        match = re.fullmatch(r"V[IL]([1-9])", upper)
        return f"VI.{match.group(1)}" if match else text

    tolerance = page_width * 0.025
    matched: list[tuple[float, str]] = []
    for center in code_columns:
        options = [(abs(word.center_x - center), word.text) for word in candidate.short_references]
        if options:
            distance, text = min(options)
            if distance <= tolerance:
                matched.append((center, text))
    matched.sort()
    if matched:
        code = matched[0][1]
        note = matched[1][1] if len(matched) > 1 else None
        return code, normalize_note_reference(note)
    fallback = [word.text for word in sorted(candidate.short_references, key=lambda word: word.center_x)][-2:]
    return (fallback[0] if fallback else None, fallback[1] if len(fallback) > 1 else None)


def _row_from_candidate(
    candidate: RegionRowCandidate,
    headers: list[PeriodHeader],
    *,
    region: TableRegion | None,
    page_width: int,
    statement_type: str | None,
    table_title: str | None,
    unit: UnitInfo | None,
) -> StructuredTableRow:
    code, note_reference = _references_from_candidate(
        candidate, region.code_column_centers if region else [], page_width,
    )
    values = tuple(
        StructuredValue(
            evidence_period_from_table_header(
                header.normalized, raw_text=header.raw,
                parent_text=header.parent_text,
                role="TABLE_PERIOD", source="TABLE_COLUMN_HEADER",
            ),
            word.text,
            source_bbox={"left": word.left, "top": word.top,
                         "right": word.right, "bottom": word.bottom},
            source_column_ordinal=column_ordinal,
            raw_temporal_header=header.raw,
            child_header_bbox=(
                {"left": header.left, "top": header.top,
                 "right": header.right, "bottom": header.bottom}
                if header.left is not None and header.top is not None
                and header.right is not None and header.bottom is not None else None
            ),
            parent_header=header.parent_text,
            parent_header_bbox=header.parent_bbox,
        )
        for column_ordinal, (header, word) in enumerate(zip(
            sorted(headers, key=lambda item: item.center_x),
            candidate.aligned_values, strict=True,
        ))
    )
    if region:
        geometry = region.geometry_confidence
        structure = region.structure_confidence
        quality = region.table_quality_score
    else:
        tolerance = page_width * 0.13
        geometry = sum(max(0.0, 1.0 - distance / tolerance) for distance in candidate.distances) / len(candidate.distances)
        structure = 1.0
        quality = 0.45 * geometry + 0.55 * structure
    return StructuredTableRow(
        row_label=candidate.row_label, code=code, note_reference=note_reference,
        values=values, statement_type=statement_type, table_title=table_title,
        raw_unit=unit.raw if unit else None,
        normalized_unit=unit.normalized if unit else None,
        geometry_confidence=round(geometry, 4),
        structure_confidence=round(structure, 4),
        table_quality_score=round(quality, 4), raw_text=candidate.line.text,
        source_bbox={"left": candidate.line.left, "top": candidate.line.top,
                     "right": candidate.line.right, "bottom": candidate.line.bottom},
        unit_source=unit.source if unit else None,
        unit_scope=unit.scope if unit else None,
        multi_row_header=bool(region and region.multi_row_header_status == "CONFIRMED"),
        multi_row_header_status=region.multi_row_header_status if region else "NOT_DETECTED",
        header_depth=region.header_depth if region else 1,
        header_groups=tuple(region.header_groups) if region else (),
        composite_headers=tuple(
            {
                "parent": header.parent_text,
                "child": header.raw,
                "normalized": header.effective_normalized,
            }
            for header in sorted(headers, key=lambda item: item.center_x)
            if header.parent_text is not None
        ),
    )


def parse_financial_row(
    line: OCRLine,
    headers: tuple[PeriodHeader, ...],
    *,
    page_width: int,
    statement_type: str | None,
    table_title: str | None,
    unit: UnitInfo | None,
    min_layout_confidence: float,
) -> tuple[StructuredTableRow | None, bool]:
    """Backward-compatible standalone helper used by focused unit tests.

    Production extraction never calls this without a validated TableRegion.
    """
    # The compatibility helper intentionally accepts a wider candidate window so
    # callers can distinguish "not a row" from "row-like but low confidence".
    # Region-first production extraction uses the stricter configured tolerance.
    candidate = _candidate_for_line(line, list(headers), page_width, 0.20)
    if candidate is None:
        return None, False
    row = _row_from_candidate(
        candidate, list(headers), region=None, page_width=page_width,
        statement_type=statement_type, table_title=table_title, unit=unit,
    )
    if row.table_quality_score < min_layout_confidence:
        return None, True
    return row, False


def detect_financial_table(
    page_text: str,
    words: list[OCRWord] | tuple[OCRWord, ...],
    page_width: int,
    *,
    page: int = 1,
    page_height: int | None = None,
    inherited_statement_type: str | None = None,
    reporting_period_detail: dict[str, object] | None = None,
    repeated_margin_texts: set[str] | None = None,
    config: PipelineConfig | None = None,
    line_y_tolerance_ratio: float = 0.5,
    min_layout_confidence: float = 0.55,
) -> TableLayoutResult:
    """Validate regions first, then extract rows only from accepted regions."""
    config = config or PipelineConfig(
        line_y_tolerance_ratio=line_y_tolerance_ratio,
        min_layout_confidence=min_layout_confidence,
    )
    lines = group_words_into_lines(words, config.line_y_tolerance_ratio)
    heading = _find_heading(lines, page_height)
    statement_type = heading.statement_type if heading else inherited_statement_type
    canonical_titles = {
        "BALANCE_SHEET": "Báo cáo tình hình tài chính",
        "INCOME_STATEMENT": "Báo cáo kết quả hoạt động kinh doanh",
        "CASH_FLOW": "Báo cáo lưu chuyển tiền tệ",
        "NOTES": "Thuyết minh báo cáo tài chính",
    }
    table_title = heading.raw_title if heading else canonical_titles.get(statement_type)
    unit = detect_unit(page_text, source="PAGE_TEXT", scope="PAGE")
    regions = detect_table_regions(
        lines, page, page_width, page_height or max((line.bottom for line in lines), default=1),
        config, repeated_margin_texts, reporting_period_detail,
    )
    rows: list[StructuredTableRow] = []
    valid_regions = [region for region in regions if region.is_valid]
    for region in regions:
        if not region.is_valid:
            continue
        region_unit = detect_unit(
            "\n".join(line.text for line in region.lines),
            source="TABLE_REGION", scope="TABLE",
        )
        effective_unit = region_unit or (unit if len(valid_regions) == 1 else None)
        region_rows = [
            _row_from_candidate(
                candidate, region.header_candidates, region=region,
                page_width=page_width, statement_type=statement_type,
                table_title=table_title, unit=effective_unit,
            )
            for candidate in region.data_candidates
        ]
        if len(region_rows) < config.table_min_structured_rows and not config.table_allow_single_row:
            continue
        rows.extend(region_rows)
    valid_headers = next((tuple(region.header_candidates) for region in regions if region.is_valid), ())
    low_confidence = sum(region.structured_row_count for region in regions if not region.is_valid)
    return TableLayoutResult(
        statement_type, table_title, unit, valid_headers, tuple(rows),
        low_confidence, tuple(regions),
    )
