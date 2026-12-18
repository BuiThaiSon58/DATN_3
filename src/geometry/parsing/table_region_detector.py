"""High-precision, region-first financial table detection."""

from __future__ import annotations

import re
import unicodedata
from itertools import combinations
from dataclasses import dataclass, field
from statistics import median

from src.parsing.header_footer import detect_page_header_footer, normalize_margin_text
from src.parsing.heading_parser import detect_heading
from src.parsing.layout_parser import OCRLine
from src.geometry.parsing.period_parser import (
    PeriodHeader, compose_temporal_headers, detect_period_headers,
    detect_relative_period_headers, detect_split_half_year_headers, detect_temporal_parent_headers,
    is_document_period_text,
)
from src.parsing.unit_parser import detect_unit
from src.geometry.schemas.models import OCRWord, PipelineConfig

FINANCIAL_VALUE_RE = re.compile(r"^(?:\(?-?\d[\d.,]*\)?%?|[-–—])$")
SHORT_INTEGER_RE = re.compile(r"^\d{1,4}[A-Za-z]?$", re.IGNORECASE)
NOTE_REFERENCE_RE = re.compile(r"^(?:VI|VL)[1-9]$|^VLI$", re.IGNORECASE)
ENUMERATION_RE = re.compile(r"^(?:\d+|[IVX]+)[.)]$", re.IGNORECASE)


@dataclass(frozen=True)
class BBox:
    left: int
    top: int
    right: int
    bottom: int

    def to_dict(self) -> dict[str, int]:
        return {"left": self.left, "top": self.top, "right": self.right, "bottom": self.bottom}


@dataclass(frozen=True)
class RegionRowCandidate:
    line: OCRLine
    aligned_values: tuple[OCRWord, ...]
    distances: tuple[float, ...]
    row_label: str
    short_references: tuple[OCRWord, ...]


@dataclass
class TableRegion:
    page: int
    bbox: BBox
    lines: list[OCRLine]
    data_candidates: list[RegionRowCandidate]
    header_candidates: list[PeriodHeader]
    column_centers: list[float]
    code_column_centers: list[float]
    structured_row_count: int
    geometry_confidence: float
    structure_confidence: float
    table_quality_score: float
    is_valid: bool
    rejection_reasons: list[str]
    multi_row_header_status: str = "NOT_DETECTED"
    header_depth: int = 1
    header_groups: list[dict[str, object]] = field(default_factory=list)

    def to_dict(self) -> dict[str, object]:
        non_content = any(reason in {"REPEATED_PAGE_HEADER", "NON_CONTENT", "DOCUMENT_PERIOD"}
                          for reason in self.rejection_reasons)
        return {
            "page": self.page, "bbox": self.bbox.to_dict(),
            "candidate_lines": [line.text for line in self.lines],
            "numeric_column_centers": self.column_centers,
            "code_column_centers": self.code_column_centers,
            "period_candidates": [header.to_dict() for header in self.header_candidates],
            "structured_row_count": self.structured_row_count,
            "geometry_score": self.geometry_confidence,
            "structure_score": self.structure_confidence,
            "geometry_confidence": self.geometry_confidence,
            "structure_confidence": self.structure_confidence,
            "table_quality_score": self.table_quality_score,
            "decision": "TABLE" if self.is_valid else ("NON_CONTENT" if non_content else "TEXT"),
            "reasons": self.rejection_reasons,
            "multi_row_header": self.multi_row_header_status == "CONFIRMED",
            "multi_row_header_status": self.multi_row_header_status,
            "header_depth": self.header_depth,
            "header_groups": self.header_groups,
        }


def is_financial_value(text: str) -> bool:
    """Recognize raw financial values without normalizing their representation."""
    return bool(FINANCIAL_VALUE_RE.fullmatch(text.strip()))


def is_plausible_financial_row_label(text: str) -> bool:
    """Reject administrative/date/unit/title text while allowing general labels."""
    normalized = re.sub(r"\s+", " ", text).strip(" |:_-")
    lowered = normalized.casefold()
    if not 3 <= len(normalized) <= 180:
        return False
    if len(re.findall(r"[^\W\d_]", normalized, flags=re.UNICODE)) < 3:
        return False
    negative_patterns = (
        r"\bthành phố\b", r"\bphường\b", r"\bquận\b",
        r"\bcông ty\s+cổ phần\b", r"\bcho\s+kỳ\b", r"\btừ\s+ngày\b",
        r"\bđến\s+ngày\b", r"\bmẫu\s+số\b", r"\bđơn\s+vị\b",
        r"\bđiện thoại\b", r"\bfax\b", r"\bemail\b", r"\bwebsite\b",
    )
    if any(re.search(pattern, lowered) for pattern in negative_patterns):
        return False
    if is_document_period_text(normalized) or detect_heading(normalized) or detect_unit(normalized):
        return False
    if re.fullmatch(r"(?i)(?:ngày|năm|quý)\s+.*\d{4}", normalized):
        return False
    return True


def _numeric_words(line: OCRLine) -> list[OCRWord]:
    return [word for word in line.words if is_financial_value(word.text)]


def _candidate_for_line(
    line: OCRLine, headers: list[PeriodHeader], page_width: int,
    header_tolerance_ratio: float,
) -> RegionRowCandidate | None:
    numeric = _numeric_words(line)
    if len(numeric) < len(headers):
        return None
    tolerance = page_width * header_tolerance_ratio
    ordered_headers = sorted(headers, key=lambda item: item.center_x)
    ordered_numeric = sorted(enumerate(numeric), key=lambda item: item[1].center_x)
    assignments = []
    for selected in combinations(ordered_numeric, len(ordered_headers)):
        distances = [abs(word.center_x - header.center_x)
                     for (_, word), header in zip(selected, ordered_headers, strict=True)]
        if all(distance <= tolerance for distance in distances):
            assignments.append((sum(distances), selected, distances))
    if not assignments:
        return None
    _, selected, distances = min(assignments, key=lambda item: item[0])
    used = {index for index, _ in selected}
    aligned = [word for _, word in selected]
    extras = [word for index, word in enumerate(numeric) if index not in used]
    allowed_extras = [word for word in extras if (
        SHORT_INTEGER_RE.fullmatch(word.text) or
        (ENUMERATION_RE.fullmatch(word.text) and word.center_x < page_width * 0.45)
    )]
    if len(extras) != len(allowed_extras) or len(extras) > 3:
        return None
    first_value_left = min(word.left for word in aligned)
    prefix_words = [word for word in line.words if word.right < first_value_left]
    short_references = tuple(
        word for word in prefix_words
        if SHORT_INTEGER_RE.fullmatch(word.text) or NOTE_REFERENCE_RE.fullmatch(word.text)
    )
    excluded_ids = {id(word) for word in short_references}
    label_parts = [word.text for word in prefix_words
                   if id(word) not in excluded_ids and not ENUMERATION_RE.fullmatch(word.text)]
    row_label = " ".join(label_parts).strip(" |:-")
    if not is_plausible_financial_row_label(row_label):
        return None
    return RegionRowCandidate(line, tuple(aligned), tuple(distances), row_label, short_references)


def _merge_multiline_candidates(
    lines: list[OCRLine], headers: list[PeriodHeader], page_width: int,
    header_tolerance_ratio: float, merge_ratio: float,
) -> list[RegionRowCandidate]:
    heights = [max(1, line.bottom - line.top) for line in lines]
    typical_height = median(heights) if heights else 1.0
    candidates: list[RegionRowCandidate] = []
    for index, line in enumerate(lines):
        direct = _candidate_for_line(line, headers, page_width, header_tolerance_ratio)
        merged: RegionRowCandidate | None = None
        if index > 0 and not _numeric_words(lines[index - 1]):
            previous = lines[index - 1]
            gap = line.top - previous.bottom
            same_left_cluster = abs(line.left - previous.left) <= page_width * 0.05
            previous_stays_left = previous.right < min(header.center_x for header in headers) - page_width * 0.08
            if 0 <= gap <= typical_height * merge_ratio and same_left_cluster and previous_stays_left:
                combined = OCRLine(previous.words + line.words)
                candidate = _candidate_for_line(combined, headers, page_width, header_tolerance_ratio)
                if candidate and len(candidate.row_label.split()) <= 24:
                    merged = candidate
        if merged:
            candidates.append(merged)
        elif direct:
            candidates.append(direct)
    return candidates


def _cluster_short_reference_columns(candidates: list[RegionRowCandidate], page_width: int,
                                     tolerance_ratio: float) -> list[float]:
    clusters: list[list[float]] = []
    tolerance = page_width * tolerance_ratio
    for candidate in candidates:
        for word in candidate.short_references:
            if word.center_x >= min(value.center_x for value in candidate.aligned_values):
                continue
            cluster = next((values for values in clusters
                            if abs(sum(values) / len(values) - word.center_x) <= tolerance), None)
            if cluster is None:
                clusters.append([word.center_x])
            else:
                cluster.append(word.center_x)
    centers = [sum(values) / len(values) for values in clusters if len(values) >= 2]
    return sorted(centers)[-2:]


def _bbox(lines: list[OCRLine]) -> BBox:
    return BBox(min(line.left for line in lines), min(line.top for line in lines),
                max(line.right for line in lines), max(line.bottom for line in lines))


def _hierarchical_headers(
    lines: list[OCRLine], header_index: int, headers: list[PeriodHeader], page_width: int,
) -> tuple[list[PeriodHeader], str, list[dict[str, object]]]:
    """Find the closest semantic parent row above a physical child-header row."""
    child_line = lines[header_index]
    for parent_index in range(header_index - 1, max(-1, header_index - 3), -1):
        parent_line = lines[parent_index]
        gap = child_line.top - parent_line.bottom
        typical_height = max(
            1, child_line.bottom - child_line.top,
            parent_line.bottom - parent_line.top,
        )
        if gap < 0 or gap > typical_height * 2.5:
            continue
        parents = detect_temporal_parent_headers(parent_line)
        if not parents:
            continue
        return compose_temporal_headers(parents, headers, page_width)
    return list(headers), "NOT_DETECTED", []


def _fold_header_token(value: str) -> str:
    normalized = unicodedata.normalize("NFD", value.casefold().replace("đ", "d"))
    return "".join(char for char in normalized if unicodedata.category(char) != "Mn")


def _structural_child_spans(line: OCRLine) -> list[tuple[str, int, int, int, int]]:
    """Return non-temporal child cells below relative temporal parents."""
    patterns = (
        ("VALUE_BOOK", ("gia", "tri", "ghi", "so")),
        ("REPAYABLE", ("so", "co", "kha", "nang", "tra", "no")),
        ("VALUE", ("gia", "tri")),
        ("COST", ("gia", "goc")),
        ("PROVISION", ("du", "phong")),
        ("QUANTITY", ("so", "luong")),
    )
    words = list(line.words)
    folded = [re.sub(r"[^a-z0-9]+", "", _fold_header_token(word.text)) for word in words]
    found: list[tuple[int, int, str, int, int]] = []
    for semantic, tokens in patterns:
        size = len(tokens)
        for start in range(len(words) - size + 1):
            if tuple(folded[start:start + size]) != tokens:
                continue
            selected = words[start:start + size]
            found.append((start, start + size, semantic, selected[0].left, selected[-1].right))
    occupied: set[int] = set()
    output: list[tuple[str, int, int, int, int]] = []
    for start, end, semantic, left, right in sorted(found, key=lambda item: (-(item[1] - item[0]), item[0])):
        span = set(range(start, end))
        if span & occupied:
            continue
        occupied.update(span)
        output.append((semantic, left, line.top, right, line.bottom))
    return sorted(output, key=lambda item: item[1])


def _expand_relative_parent_headers(
    lines: list[OCRLine], header_index: int, headers: list[PeriodHeader], page_width: int,
) -> tuple[list[PeriodHeader], str, list[dict[str, object]]]:
    """Expand `Số cuối kỳ/Số đầu năm` over verified structural child cells.

    Expansion is accepted only when every parent owns at least one child and
    geometry assigns every detected child uniquely. This is the C8 coverage
    prerequisite at table-reparse time.
    """
    relative = [header for header in headers if header.relative_semantic]
    if len(relative) != len(headers) or len(headers) < 2:
        return headers, "NOT_DETECTED", []
    child_spans: list[tuple[str, int, int, int, int]] = []
    for line in lines[header_index + 1:header_index + 3]:
        spans = _structural_child_spans(line)
        if len(spans) >= len(headers):
            child_spans = spans
            break
    if len(child_spans) <= len(headers):
        return headers, "NOT_DETECTED", []

    ordered_parents = sorted(headers, key=lambda item: item.center_x)
    parent_centers = [header.center_x for header in ordered_parents]
    boundaries = [(left + right) / 2 for left, right in zip(parent_centers, parent_centers[1:])]
    assignments: dict[int, list[tuple[str, int, int, int, int]]] = {
        index: [] for index in range(len(ordered_parents))
    }
    for child in child_spans:
        center = (child[1] + child[3]) / 2
        parent_index = sum(center > boundary for boundary in boundaries)
        assignments[parent_index].append(child)
    if any(not children for children in assignments.values()):
        return headers, "NEEDS_REVIEW", []

    expanded: list[PeriodHeader] = []
    groups: list[dict[str, object]] = []
    for parent_index, parent in enumerate(ordered_parents):
        children = assignments[parent_index]
        parent_box = {
            "left": parent.left, "top": parent.top,
            "right": parent.right, "bottom": parent.bottom,
        }
        group_children = []
        for semantic, left, top, right, bottom in children:
            raw = semantic
            expanded.append(PeriodHeader(
                raw=raw,
                normalized=parent.normalized,
                x=(left + right) / 2,
                period_type=parent.period_type,
                left=left, top=top, right=right, bottom=bottom,
                parent_text=parent.raw,
                parent_bbox=parent_box,
                composite_normalized=parent.normalized,
                resolution_source=parent.resolution_source,
                relative_semantic=parent.relative_semantic,
            ))
            group_children.append({"child": raw, "bbox": {
                "left": left, "top": top, "right": right, "bottom": bottom,
            }})
        groups.append({
            "parent_text": parent.raw,
            "parent_bbox": parent_box,
            "semantic": parent.relative_semantic,
            "child_headers": group_children,
            "coverage_status": "COMPLETE",
        })
    return sorted(expanded, key=lambda item: item.center_x), "CONFIRMED", groups


def detect_table_regions(
    lines: list[OCRLine], page: int, page_width: int, page_height: int,
    config: PipelineConfig, repeated_margin_texts: set[str] | None = None,
    reporting_period_detail: dict[str, object] | None = None,
) -> list[TableRegion]:
    """Detect and validate table regions before any structured row extraction."""
    repeated_margin_texts = repeated_margin_texts or set()
    non_content = {
        index for index, line in enumerate(lines)
        if detect_page_header_footer(
            line, page_height, repeated_margin_texts,
            header_top_ratio=config.header_top_ratio,
            footer_bottom_ratio=config.footer_bottom_ratio,
        )
    }
    regions: list[TableRegion] = []
    detected_by_line: dict[int, list[PeriodHeader]] = {}
    for index, line in enumerate(lines):
        explicit = detect_period_headers(line)
        relative = detect_relative_period_headers(line, reporting_period_detail)
        # Explicit source dates/quarters always take precedence. Relative
        # headers supplement only distinct physical columns.
        merged = list(explicit)
        for header in relative:
            if any(abs(header.center_x - item.center_x) <= page_width * 0.03 for item in explicit):
                continue
            merged.append(header)
        detected_by_line[index] = sorted(merged, key=lambda item: item.center_x)
    for index in range(len(lines) - 1):
        split_headers = detect_split_half_year_headers(lines[index], lines[index + 1])
        if split_headers:
            detected_by_line[index].extend(split_headers)
            detected_by_line[index].sort(key=lambda item: item.center_x)
    consumed_duration_lines: set[int] = set()
    for header_index, header_line in enumerate(lines):
        if header_index in consumed_duration_lines:
            continue
        headers = detected_by_line[header_index]
        # A duration header is often printed on two adjacent rows (start date,
        # then end date) over the same numeric columns. Merge it before region
        # validation so the table is emitted once, with semantically correct
        # column periods.
        if len(headers) >= config.table_min_numeric_columns and header_index + 1 < len(lines):
            next_headers = detected_by_line[header_index + 1]
            next_line = lines[header_index + 1]
            near = next_line.top - header_line.bottom <= max(1, header_line.bottom - header_line.top) * 1.5
            aligned = len(headers) == len(next_headers) and all(
                abs(first.center_x - second.center_x) <= page_width * config.table_header_alignment_tolerance_ratio
                for first, second in zip(sorted(headers, key=lambda item: item.center_x),
                                         sorted(next_headers, key=lambda item: item.center_x), strict=True)
            )
            if near and aligned:
                headers = [PeriodHeader(
                    f"{first.raw} – {second.raw}",
                    f"{first.normalized}/{second.normalized}",
                    (first.center_x + second.center_x) / 2,
                    "PERIOD_RANGE",
                    min(first.left or 0, second.left or 0),
                    min(first.top or header_line.top, second.top or next_line.top),
                    max(first.right or 0, second.right or 0),
                    max(first.bottom or header_line.bottom, second.bottom or next_line.bottom),
                ) for first, second in zip(
                    sorted(headers, key=lambda item: item.center_x),
                    sorted(next_headers, key=lambda item: item.center_x), strict=True,
                )]
                consumed_duration_lines.add(header_index + 1)
        multirow_status = "NOT_DETECTED"
        header_groups: list[dict[str, object]] = []
        if headers:
            expanded, relative_status, relative_groups = _expand_relative_parent_headers(
                lines, header_index, headers, page_width,
            )
            if relative_status != "NOT_DETECTED":
                headers = expanded
                multirow_status = relative_status
                header_groups = relative_groups
        if headers:
            if multirow_status == "NOT_DETECTED":
                headers, multirow_status, header_groups = _hierarchical_headers(
                    lines, header_index, headers, page_width,
                )
        document_period = is_document_period_text(header_line.text) or any(
            header.period_type == "DOCUMENT_PERIOD" for header in headers
        )
        if header_index in non_content and headers:
            regions.append(TableRegion(
                page, _bbox([header_line]), [header_line], [], headers, [], [], 0,
                0.0, 0.0, 0.0, False,
                ["REPEATED_PAGE_HEADER", "DOCUMENT_PERIOD" if document_period else "NON_CONTENT"],
            ))
            continue
        headers = [header for header in headers if header.period_type != "DOCUMENT_PERIOD"]
        if len(headers) < config.table_min_numeric_columns:
            continue
        if document_period:
            regions.append(TableRegion(
                page, _bbox([header_line]), [header_line], [], headers, [], [], 0,
                0.0, 0.0, 0.0, False, ["DOCUMENT_PERIOD"],
            ))
            continue
        following: list[OCRLine] = []
        consecutive_misses = 0
        previous = header_line
        for index in range(header_index + 1, min(len(lines), header_index + 55)):
            line = lines[index]
            if index in non_content:
                continue
            if len(detected_by_line.get(index) or []) >= config.table_min_numeric_columns:
                # A new temporal header starts a separate table. Without this
                # boundary, an earlier explicit-period region can swallow a
                # later relative-period table and make E2 select the wrong
                # header even when E1 found the correct row.
                break
            typical_height = max(1, previous.bottom - previous.top)
            if following and line.top - previous.bottom > typical_height * 4:
                break
            if detect_heading(line.text) and any(
                _candidate_for_line(candidate, headers, page_width,
                                    config.table_header_alignment_tolerance_ratio)
                for candidate in following
            ):
                break
            following.append(line)
            if _candidate_for_line(line, headers, page_width, config.table_header_alignment_tolerance_ratio):
                consecutive_misses = 0
            else:
                consecutive_misses += 1
            has_aligned_row = any(
                _candidate_for_line(candidate, headers, page_width,
                                    config.table_header_alignment_tolerance_ratio)
                for candidate in following
            )
            miss_limit = 4 if has_aligned_row else 8
            if consecutive_misses >= miss_limit and len(following) >= miss_limit:
                break
            previous = line
        candidates = _merge_multiline_candidates(
            following, headers, page_width,
            config.table_header_alignment_tolerance_ratio,
            config.row_merge_y_tolerance_ratio,
        )
        region_lines = [header_line] + following
        row_count = len(candidates)
        required_rows = 1 if config.table_allow_single_row else config.table_min_structured_rows
        reasons: list[str] = ["TWO_PERIOD_HEADERS"]
        if row_count >= required_rows:
            reasons.append("MULTIPLE_ALIGNED_ROWS" if row_count > 1 else "EXPLICIT_SINGLE_ROW")
        else:
            reasons.append("INSUFFICIENT_ALIGNED_ROWS")
        header_tolerance = page_width * config.table_header_alignment_tolerance_ratio
        all_distances = [distance for candidate in candidates for distance in candidate.distances]
        header_alignment = (sum(max(0.0, 1.0 - distance / header_tolerance) for distance in all_distances)
                            / len(all_distances) if all_distances else 0.0)
        column_centers = [
            sum(candidate.aligned_values[index].center_x for candidate in candidates) / row_count
            for index in range(len(headers))
        ] if candidates else []
        # Financial values are conventionally right-aligned. Their centers
        # move substantially with digit count, so center-based stability
        # rejects otherwise clean columns. Use the source-visible right edge
        # for validation while retaining centers for downstream diagnostics.
        column_right_edges = [
            sum(candidate.aligned_values[index].right for candidate in candidates) / row_count
            for index in range(len(headers))
        ] if candidates else []
        column_tolerance = page_width * config.table_column_x_tolerance_ratio
        stability_scores = []
        for column_index, right_edge in enumerate(column_right_edges):
            deviations = [abs(candidate.aligned_values[column_index].right - right_edge) for candidate in candidates]
            stability_scores.extend(max(0.0, 1.0 - deviation / column_tolerance) for deviation in deviations)
        stability = sum(stability_scores) / len(stability_scores) if stability_scores else 0.0
        geometry = round(0.40 * header_alignment + 0.60 * stability, 4)
        label_score = (sum(is_plausible_financial_row_label(candidate.row_label) for candidate in candidates)
                       / row_count if row_count else 0.0)
        row_score = min(1.0, row_count / config.table_min_structured_rows)
        structure = round(0.35 * row_score + 0.25 + 0.20 * label_score + 0.20 * (1.0 if candidates else 0.0), 4)
        quality = round(0.45 * geometry + 0.55 * structure, 4)
        if stability >= 0.70:
            reasons.append("STABLE_NUMERIC_COLUMNS")
        else:
            reasons.append("UNSTABLE_NUMERIC_COLUMNS")
        valid = (
            row_count >= required_rows
            and stability >= 0.70
            and structure >= config.table_min_structure_score
            and quality >= config.table_min_structure_score
        )
        if not valid:
            reasons.append("REGION_VALIDATION_FAILED")
        regions.append(TableRegion(
            page=page, bbox=_bbox(region_lines), lines=region_lines,
            data_candidates=candidates, header_candidates=headers,
            column_centers=column_centers,
            code_column_centers=_cluster_short_reference_columns(candidates, page_width,
                                                                  config.table_column_x_tolerance_ratio),
            structured_row_count=row_count, geometry_confidence=geometry,
            structure_confidence=structure, table_quality_score=quality,
            is_valid=valid, rejection_reasons=reasons,
            multi_row_header_status=multirow_status,
            header_depth=2 if multirow_status in {"CONFIRMED", "NEEDS_REVIEW"} else 1,
            header_groups=header_groups,
        ))
    return regions
