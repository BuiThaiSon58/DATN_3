#!/usr/bin/env python3
"""Run RQ1c SG-STR on the single unified independent benchmark."""

from __future__ import annotations

import argparse
import calendar
import copy
import hashlib
import importlib.util
import json
import re
import sys
import time
import unicodedata
from collections import Counter, defaultdict
from datetime import date, timedelta
from pathlib import Path


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
BENCH = ROOT / "chunk" / "benchmark"
PIPELINE = ROOT / "chunk" / "pipeline_v2"
LEGACY = ROOT / "data" / "gold" / "rq1" / "rq1c_audit" / "experiment" / "run_rq1c.py"
sys.path.insert(0, str(BENCH / "scripts"))
sys.path.insert(0, str(BENCH / "scripts" / "sgstr_relative"))
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(PIPELINE))

from src.parsing.layout_parser import group_words_into_lines  # noqa: E402
from src.parsing.pdf_parser import native_words_from_page  # noqa: E402
from src.parsing.table_layout_parser import detect_financial_table  # noqa: E402
from src.schemas.models import OCRWord, PipelineConfig  # noqa: E402
from failure_taxonomy import classify_failure_reason, summarize_failures  # noqa: E402


from begin_period import (
    amount_pairs, apply_source_scope, build_target, collect_comparative_evidence,
    direct_column_evidence, primary_statement_text, resolve_begin_period,
)
from sgstr import E2_CONFIGS  # noqa: E402


E2_LEVELS = set(E2_CONFIGS)

SCOPE_COLUMN = "COLUMN_SCOPED"
SCOPE_COLUMN_GROUP = "COLUMN_GROUP_SCOPED"
SCOPE_ROW = "ROW_SCOPED"
SCOPE_TABLE = "TABLE_SCOPED"
SCOPE_STATEMENT = "STATEMENT_SCOPED"

SNAPSHOT_CUE_RE = re.compile(
    r"\b(tai ngay|so du (tai ngay|cuoi ky|dau ky|cuoi nam|dau nam)|"
    r"so (cuoi ky|dau ky|cuoi nam|dau nam)|"
    r"tien va (cac khoan )?tuong duong tien (dau ky|cuoi ky|cuoi nam))\b"
)
DURATION_CUE_RE = re.compile(
    r"\b(phat sinh trong ky|tang trong ky|giam trong ky|trich lap trong ky|"
    r"hoan nhap trong ky|luy ke tu dau nam|trong ky|ky [0-9ivx]+ thang|"
    r"[0-9]+ thang(?: ket thuc)?|cho (ky|nam tai chinh)|tu ngay|"
    r"quy\s*[ivx0-9]+(?:\s*(?:nam|/)\s*\d{4})?)\b"
)


def _normalize_temporal_ocr_text(text: str) -> str:
    """Normalize only recurrent OCR corruptions inside temporal expressions.

    The raw source is always retained separately in evidence traces.  These
    replacements are deliberately token-scoped; this helper must not be used
    to rewrite candidate content or invent a missing date.
    """
    value = _fold_temporal(text)
    replacements = (
        (r"\btir\b|\btn\b", "tu"),
        (r"\bng(?:dy|iy|ly|ny|riy)\b", "ngay"),
        (r"\b(?:ddn|diin|d6n)\b", "den"),
        (r"\bth(?:6|s|o)n?g?s?\b", "thang"),
        (r"\bk6t\b", "ket"),
        (r"\bth(?:\[c|ic|ric)\b", "thuc"),
    )
    for pattern, replacement in replacements:
        value = re.sub(pattern, replacement, value)
    return re.sub(r"\s+", " ", value).strip()


def _fold_temporal(text: str) -> str:
    value = unicodedata.normalize("NFD", str(text or ""))
    value = "".join(char for char in value if unicodedata.category(char) != "Mn")
    return re.sub(r"\s+", " ", value.casefold()).strip()


def _row_temporal_semantic(source_row: dict | None) -> dict:
    row = source_row or {}
    raw = str(row.get("source_row_label") or "")
    folded = _fold_temporal(raw)
    snapshot = bool(re.search(
        r"\b(so du (tai ngay|cuoi ky|dau ky|cuoi nam|dau nam)|"
        r"so (cuoi ky|dau ky|cuoi nam|dau nam)|"
        r"tien va (cac khoan )?tuong duong tien (dau ky|cuoi ky|cuoi nam))\b",
        folded,
    ))
    duration = bool(re.search(
        r"\b(phat sinh trong ky|tang trong ky|giam trong ky|trich lap trong ky|"
        r"hoan nhap trong ky|luy ke tu dau nam|trong ky)\b",
        folded,
    ))
    semantic = "CONFLICT" if snapshot and duration else (
        "POINT_IN_TIME" if snapshot else ("RANGE" if duration else "UNSPECIFIED")
    )
    return {
        "row_label_raw": raw,
        "row_label_bbox": row.get("source_row_bbox"),
        "row_temporal_cue": raw if semantic != "UNSPECIFIED" else None,
        "row_temporal_semantic": semantic,
        "row_scope_status": "E1_SOURCE_ROW_VERIFIED" if raw else "MISSING",
    }


def _bbox_from(value: dict | None) -> dict | None:
    box = value or {}
    if not all(key in box and box.get(key) is not None for key in ("left", "top", "right", "bottom")):
        return None
    return {key: int(box[key]) for key in ("left", "top", "right", "bottom")}


def _evidence_id(page_number: int | None, kind: str, index: int) -> str:
    page = f"p{int(page_number):04d}" if page_number else "p_unknown"
    return f"{page}_{kind}_{index:03d}"


def _cue_semantic(text: str) -> str:
    folded = _normalize_temporal_ocr_text(text)
    snapshot = bool(SNAPSHOT_CUE_RE.search(folded))
    duration = bool(DURATION_CUE_RE.search(folded))
    if snapshot and duration:
        return "AMBIGUOUS"
    if snapshot:
        return "AS_OF"
    if duration:
        return "DURATION"
    return "UNSPECIFIED"


def _header_center(header: dict) -> float | None:
    box = _bbox_from(header.get("bbox") or {})
    return (box["left"] + box["right"]) / 2 if box else None


def _temporal_spans_from_words(words: list[dict]) -> list[dict]:
    """Extract non-overlapping temporal cue spans from one OCR line."""
    candidates: list[tuple[int, int, dict]] = []
    groups: list[tuple[int, int]] = []
    group_start = 0
    for index in range(1, len(words)):
        prior_width = max(1, int(words[index - 1]["right"]) - int(words[index - 1]["left"]))
        gap = int(words[index]["left"]) - int(words[index - 1]["right"])
        if gap > max(60, prior_width * 3):
            groups.append((group_start, index))
            group_start = index
    if words:
        groups.append((group_start, len(words)))
    for group_start, group_end in groups:
        for start in range(group_start, group_end):
            for length in range(2, min(10, group_end - start) + 1):
                selected = words[start:start + length]
                raw = " ".join(str(word.get("text") or "") for word in selected)
                semantic = _cue_semantic(raw)
                if semantic not in {"AS_OF", "DURATION"}:
                    continue
                folded = _normalize_temporal_ocr_text(raw)
                if semantic == "AS_OF" and not SNAPSHOT_CUE_RE.search(folded):
                    continue
                if semantic == "DURATION" and not DURATION_CUE_RE.search(folded):
                    continue
                box = {
                    "left": min(int(word["left"]) for word in selected),
                    "top": min(int(word["top"]) for word in selected),
                    "right": max(int(word["right"]) for word in selected),
                    "bottom": max(int(word["bottom"]) for word in selected),
                }
                candidates.append((start, start + length, {
                    "raw_text": raw, "bbox": box, "semantic": semantic,
                    "token_ids": [str(word["token_id"]) for word in selected],
                    "span_rule": "COLUMN_CENTRIC_OCR_TOKEN_SPAN",
                }))
    selected_spans: list[dict] = []
    occupied: set[int] = set()
    for start, end, span in sorted(candidates, key=lambda row: (-(row[1] - row[0]), row[0])):
        indexes = set(range(start, end))
        if indexes & occupied:
            continue
        occupied.update(indexes)
        selected_spans.append(span)
    return sorted(selected_spans, key=lambda row: (row["bbox"]["top"], row["bbox"]["left"]))


def _reconstruct_composite_parents(
    region_periods: list[dict],
    semantic_context: dict,
    table_region: dict,
    *,
    require_inside_table: bool = False,
) -> list[dict | None]:
    """Recover a parent only when one visible line has a verified column scope.

    This is inference-time source reconstruction. It never mutates chunks and
    deliberately refuses to expand a parent beyond the child columns whose
    centres are geometrically covered (C8).
    """
    output: list[dict | None] = []
    table_box = _bbox_from(table_region.get("bbox") or {})
    lines = semantic_context.get("local_lines") or []
    for header in region_periods:
        existing = header.get("composite_header") or {}
        if existing:
            existing_box = _bbox_from(existing.get("parent_bbox") or {})
            covered = []
            if existing_box:
                padding = max(20, (existing_box["right"] - existing_box["left"]) // 10)
                covered = [
                    index for index, candidate in enumerate(region_periods)
                    if (center := _header_center(candidate)) is not None
                    and existing_box["left"] - padding <= center <= existing_box["right"] + padding
                ]
            explicit_expected = existing.get("expected_child_ordinals")
            expected_verified = bool(
                explicit_expected is not None
                and existing.get("expected_membership_source")
                and existing.get("expected_membership_verification_status") == "VERIFIED"
            )
            output.append({
                "raw_text": existing.get("parent"),
                "bbox": existing_box,
                "scope": SCOPE_COLUMN_GROUP,
                "scope_verified": True,
                "scope_rule": "PARSER_COMPOSITE_HEADER_WITH_GEOMETRY",
                "semantic": _cue_semantic(str(existing.get("parent") or "")),
                "covered_column_ordinals": covered,
                # Expected membership must not be copied from observed
                # geometric coverage or successful child assignment.  Legacy
                # parser composites rarely carry an independent group
                # boundary proof, so retain the observation but mark the
                # expectation unverified instead of manufacturing equality.
                "expected_child_ordinals": (
                    sorted({int(value) for value in explicit_expected})
                    if expected_verified else None
                ),
                "expected_membership_source": (
                    existing.get("expected_membership_source")
                    if expected_verified else None
                ),
                "expected_membership_evidence_ids": (
                    list(existing.get("expected_membership_evidence_ids") or [])
                    if expected_verified else []
                ),
                "expected_membership_verification_status": (
                    "VERIFIED" if expected_verified else "UNVERIFIED"
                ),
                "coverage_evidence_ids": [],
                "token_ids": [],
                "composition_rule": "PARSER_COMPOSITE_HEADER_WITH_GEOMETRY",
            })
            continue
        child_box = _bbox_from(header.get("bbox") or {})
        child_center = _header_center(header)
        if not child_box or child_center is None:
            output.append(None)
            continue
        candidates = []
        for line in lines:
            spans = line.get("temporal_spans") or []
            if not spans:
                spans = [{
                    "raw_text": str(line.get("raw_text") or ""),
                    "semantic": _cue_semantic(str(line.get("raw_text") or "")),
                    "bbox": _bbox_from(line.get("bbox") or {}),
                    "token_ids": [],
                    "span_rule": "LEGACY_SOURCE_LINE_FALLBACK",
                }]
            for span in spans:
                raw = str(span.get("raw_text") or "")
                semantic = str(span.get("semantic") or "UNSPECIFIED")
                box = _bbox_from(span.get("bbox") or {})
                if semantic == "UNSPECIFIED" or not box:
                    continue
                if require_inside_table and table_box and box["bottom"] < table_box["top"]:
                    continue
                if box["bottom"] > child_box["top"] or child_box["top"] - box["bottom"] > 240:
                    continue
                if table_box and (box["right"] < table_box["left"] or box["left"] > table_box["right"]):
                    continue
                tolerance = max(20, (child_box["right"] - child_box["left"]) // 2)
                if not (box["left"] - tolerance <= child_center <= box["right"] + tolerance):
                    continue
                covered = [
                    index for index, candidate in enumerate(region_periods)
                    if (center := _header_center(candidate)) is not None
                    and box["left"] - tolerance <= center <= box["right"] + tolerance
                ]
                if not covered:
                    continue
                candidates.append((
                    child_box["top"] - box["bottom"], raw, box, semantic,
                    covered, list(span.get("token_ids") or []), span.get("span_rule"),
                ))
        candidates.sort(key=lambda item: item[0])
        if not candidates or (len(candidates) > 1 and candidates[0][0] == candidates[1][0]):
            output.append(None)
            continue
        _, raw, box, semantic, covered, token_ids, span_rule = candidates[0]
        output.append({
            "raw_text": raw,
            "bbox": box,
            "scope": SCOPE_COLUMN_GROUP if len(covered) > 1 else SCOPE_COLUMN,
            "covered_column_ordinals": covered,
            "scope_verified": True,
            "scope_rule": "UNIQUE_COLUMN_SCOPED_TEMPORAL_SPAN_COVERS_CHILD_CENTER",
            "semantic": semantic,
            "token_ids": token_ids,
            "composition_rule": span_rule,
            # A temporal span bbox proves observed coverage, not the complete
            # membership intended by the logical parent group.  Until a
            # separate structural boundary is recovered, C8 must treat the
            # expected set as UNVERIFIED.
            "expected_child_ordinals": None,
            "expected_membership_source": None,
            "expected_membership_evidence_ids": [],
            "expected_membership_verification_status": "UNVERIFIED",
            "coverage_evidence_ids": list(token_ids),
        })
    return output


def _compose_scoped_header_paths(
    region_periods: list[dict],
    reconstructed_parents: list[dict | None],
    table_region: dict,
) -> list[dict]:
    """Build traceable Table -> Parent -> Child -> Column header paths.

    This function does not infer a period. It publishes only structural
    relationships supported by source geometry, so a page-level duration cue
    cannot be broadcast to unrelated columns.
    """
    table_box = _bbox_from(table_region.get("bbox") or {})
    output: list[dict] = []
    for ordinal, header in enumerate(region_periods):
        child_box = _bbox_from(header.get("bbox") or {})
        parent = reconstructed_parents[ordinal] if ordinal < len(reconstructed_parents) else None
        parent_verified = bool(
            parent
            and parent.get("scope_verified")
            and ordinal in (parent.get("covered_column_ordinals") or [ordinal])
        )
        output.append({
            "path_id": f"table_header_path_{ordinal}",
            "source_column_ordinal": ordinal,
            "table": {
                "bbox": table_box,
                "scope_status": "VERIFIED" if table_box else "UNVERIFIED",
                "title": table_region.get("title"),
            },
            "parent_header": ({
                "raw_text": parent.get("raw_text"),
                "bbox": parent.get("bbox"),
                "semantic_role": parent.get("semantic"),
                "covered_column_ordinals": parent.get("covered_column_ordinals"),
                "scope_rule": parent.get("scope_rule"),
                "token_ids": parent.get("token_ids") or [],
                "expected_child_ordinals": parent.get("expected_child_ordinals"),
                "expected_membership_source": parent.get("expected_membership_source"),
                "expected_membership_evidence_ids": parent.get("expected_membership_evidence_ids") or [],
                "expected_membership_verification_status": parent.get(
                    "expected_membership_verification_status", "UNVERIFIED"
                ),
                "coverage_evidence_ids": parent.get("coverage_evidence_ids") or [],
                "scope_status": "VERIFIED" if parent_verified else "UNVERIFIED",
            } if parent else None),
            "child_header": {
                "raw_text": header.get("raw"),
                "normalized": header.get("normalized"),
                "bbox": child_box,
                "relative_semantic": header.get("relative_semantic"),
                "scope_status": "VERIFIED" if child_box else "UNVERIFIED",
            },
            "numeric_column": {
                "ordinal": ordinal,
                "center_x": header.get("center_x"),
                "scope_status": "VERIFIED" if header.get("center_x") is not None else "UNVERIFIED",
            },
            "relationship_status": (
                "VERIFIED"
                if table_box and child_box and (not parent or parent_verified)
                else "UNVERIFIED"
            ),
        })
    return output


def _attach_repeated_child_group_membership_contract(
    evidence: list[dict],
    region_periods: list[dict],
) -> None:
    """Verify parent membership without copying E2's assigned membership.

    Some financial tables expose logical groups as a repeated child-header
    sequence, for example ``2025, 2024 | 2025, 2024``, while the parent labels
    above those groups are ``Quarter II | Year-to-date``.  The repeated child
    structure determines the expected groups; nearest-parent geometry provides
    the observed coverage.  E2 value assignments are deliberately not used to
    construct either set.

    A single detected parent, an incomplete repeat, a geometric tie, or a
    disagreement between the two independent views remains UNVERIFIED.
    """
    if len(evidence) != len(region_periods) or len(evidence) < 2:
        return
    unique_parents: dict[tuple, dict] = {}
    for item in evidence:
        parent = item.get("parent_header") or {}
        box = _bbox_from({
            "left": parent.get("left"), "top": parent.get("top"),
            "right": parent.get("right"), "bottom": parent.get("bottom"),
        })
        if not box:
            return
        signature = (
            str(parent.get("raw") or ""), box["left"], box["top"],
            box["right"], box["bottom"],
        )
        unique_parents.setdefault(signature, {"box": box, "items": []})["items"].append(item)
    group_count = len(unique_parents)
    if group_count < 2 or len(region_periods) % group_count:
        return
    group_width = len(region_periods) // group_count
    child_sequence = [
        (str(row.get("period_type") or ""), str(row.get("normalized") or ""))
        for row in region_periods
    ]
    if any(not period_type or not normalized for period_type, normalized in child_sequence):
        return
    template = child_sequence[:group_width]
    if any(
        child_sequence[start:start + group_width] != template
        for start in range(0, len(child_sequence), group_width)
    ):
        return
    ordered_parents = sorted(
        unique_parents.items(),
        key=lambda row: (row[1]["box"]["left"] + row[1]["box"]["right"]) / 2,
    )
    parent_centers = [
        (data["box"]["left"] + data["box"]["right"]) / 2
        for _, data in ordered_parents
    ]
    child_centers = [_header_center(row) for row in region_periods]
    if any(center is None for center in child_centers):
        return
    observed_by_parent: list[list[int]] = [[] for _ in ordered_parents]
    for ordinal, child_center in enumerate(child_centers):
        distances = [abs(float(child_center) - center) for center in parent_centers]
        minimum = min(distances)
        if sum(abs(distance - minimum) < 1e-6 for distance in distances) != 1:
            return
        observed_by_parent[distances.index(minimum)].append(ordinal)
    expected_by_parent = [
        list(range(index * group_width, (index + 1) * group_width))
        for index in range(group_count)
    ]
    if observed_by_parent != expected_by_parent:
        return
    for parent_index, (signature, data) in enumerate(ordered_parents):
        expected = expected_by_parent[parent_index]
        evidence_ids = [f"child_header_bbox_column_{ordinal}" for ordinal in expected]
        for item in data["items"]:
            parent = item["parent_header"]
            parent["expected_child_ordinals"] = list(expected)
            parent["covered_column_ordinals"] = list(observed_by_parent[parent_index])
            parent["expected_membership_source"] = (
                "REPEATED_CHILD_HEADER_SEQUENCE_AND_ORDERED_PARENT_GEOMETRY"
            )
            parent["expected_membership_evidence_ids"] = list(evidence_ids)
            parent["expected_membership_verification_status"] = "VERIFIED"
            parent["coverage_evidence_ids"] = [
                f"nearest_parent_geometry_column_{ordinal}" for ordinal in expected
            ]
            item["parent_membership_required"] = True


def _build_temporal_evidence_context(
    *,
    value_index: int,
    item: dict,
    source_header: dict,
    parent: dict | None,
    semantic_context: dict,
    table_region: dict,
    source_section: str | None,
    section_trace: dict,
    page_number: int | None,
    include_local_cues: bool = False,
) -> dict:
    child_text = str(source_header.get("raw") or "")
    child = {
        "evidence_id": _evidence_id(page_number, "child", value_index),
        "kind": "CHILD_HEADER",
        "raw_text": child_text,
        "normalized": source_header.get("normalized"),
        "bbox": _bbox_from(source_header.get("bbox") or {}),
        "token_ids": [],
        "semantic_role": _cue_semantic(child_text),
        "scope": SCOPE_COLUMN,
        "scope_status": "VERIFIED" if source_header.get("bbox") else "UNVERIFIED",
        "source_column_ordinal": item.get("source_column_ordinal", value_index),
    }
    evidence = [child]
    if parent:
        evidence.append({
            "evidence_id": _evidence_id(page_number, "parent", value_index),
            "kind": "PARENT_HEADER",
            "raw_text": parent.get("raw_text"),
            "bbox": parent.get("bbox"),
            "token_ids": parent.get("token_ids") or [],
            "semantic_role": parent.get("semantic"),
            "scope": parent.get("scope"),
            "scope_status": "VERIFIED" if parent.get("scope_verified") else "UNVERIFIED",
            "scope_rule": parent.get("scope_rule"),
            "covered_column_ordinals": parent.get("covered_column_ordinals"),
            "expected_child_ordinals": parent.get("expected_child_ordinals"),
            "expected_membership_source": parent.get("expected_membership_source"),
            "expected_membership_evidence_ids": parent.get("expected_membership_evidence_ids") or [],
            "expected_membership_verification_status": parent.get(
                "expected_membership_verification_status", "UNVERIFIED"
            ),
            "coverage_evidence_ids": parent.get("coverage_evidence_ids") or [],
        })
    row_text = str(semantic_context.get("row_label_raw") or "")
    if row_text:
        evidence.append({
            "evidence_id": _evidence_id(page_number, "row", value_index),
            "kind": "ROW_LABEL",
            "raw_text": row_text,
            "bbox": _bbox_from(semantic_context.get("row_label_bbox") or {}),
            "token_ids": [],
            "semantic_role": {
                "POINT_IN_TIME": "AS_OF", "RANGE": "DURATION",
                "CONFLICT": "AMBIGUOUS",
            }.get(semantic_context.get("row_temporal_semantic"), "UNSPECIFIED"),
            "scope": SCOPE_ROW,
            "scope_status": "VERIFIED",
        })
    title = str(table_region.get("title") or "")
    if title:
        evidence.append({
            "evidence_id": _evidence_id(page_number, "table", value_index),
            "kind": "TABLE_TITLE",
            "raw_text": title,
            "bbox": _bbox_from(table_region.get("bbox") or {}),
            "token_ids": [],
            "semantic_role": _cue_semantic(title),
            "scope": SCOPE_TABLE,
            "scope_status": "VERIFIED",
        })
    if source_section:
        evidence.append({
            "evidence_id": _evidence_id(page_number, "statement", value_index),
            "kind": "STATEMENT_CONTEXT",
            "raw_text": section_trace.get("scope_evidence_text"),
            "bbox": section_trace.get("scope_evidence_bbox"),
            "token_ids": section_trace.get("scope_evidence_token_ids") or [],
            "semantic_role": "AS_OF" if source_section == "FINANCIAL_POSITION" else "DURATION",
            "scope": SCOPE_STATEMENT,
            "scope_status": "VERIFIED",
            "statement_family": source_section,
            "scope_rule": section_trace.get("scope_resolution_rule"),
        })
    if include_local_cues:
        cue_index = 0
        for cue in (
            list(semantic_context.get("local_snapshot_cues") or [])
            + list(semantic_context.get("local_duration_cues") or [])
        ):
            evidence.append({
                "evidence_id": _evidence_id(
                    page_number, "local_context", value_index * 100 + cue_index,
                ),
                "kind": "LOCAL_TABLE_CONTEXT",
                "raw_text": cue.get("raw_text"),
                "normalized_text": cue.get("normalized_text"),
                "bbox": cue.get("bbox"),
                "token_ids": [],
                "semantic_role": cue.get("semantic_role"),
                "scope": cue.get("scope"),
                "scope_status": cue.get("scope_status"),
                "scope_rule": cue.get("scope_rule"),
            })
            cue_index += 1
    return {
        "value_index": value_index,
        "source_column_ordinal": item.get("source_column_ordinal", value_index),
        "page": page_number,
        "evidence_items": evidence,
        "used_evidence_ids": [],
        "rejected_evidence": [],
    }


def _resolve_temporal_semantic(context: dict) -> tuple[str, list[str], list[dict], str | None]:
    """Resolve AS_OF/DURATION before constructing a canonical period."""
    verified = [
        item for item in context.get("evidence_items") or []
        if item.get("scope_status") == "VERIFIED"
    ]
    by_kind: dict[str, list[dict]] = defaultdict(list)
    for item in verified:
        by_kind[str(item.get("kind") or "")].append(item)
    rejected = [
        {"evidence_id": item.get("evidence_id"), "reason": "SOURCE_SCOPE_UNVERIFIED"}
        for item in context.get("evidence_items") or []
        if item.get("scope_status") != "VERIFIED"
    ]
    unverified_roles = {
        item.get("semantic_role")
        for item in context.get("evidence_items") or []
        if item.get("scope_status") != "VERIFIED"
    }
    # Narrow source evidence has precedence only when it is semantically
    # explicit. Generic row labels remain UNSPECIFIED.
    for kind in ("ROW_LABEL", "CHILD_HEADER", "PARENT_HEADER"):
        explicit = [
            item for item in by_kind.get(kind, [])
            if item.get("semantic_role") in {"AS_OF", "DURATION", "AMBIGUOUS"}
        ]
        semantics = {item.get("semantic_role") for item in explicit}
        if "AMBIGUOUS" in semantics or len(semantics) > 1:
            return "AMBIGUOUS", [], rejected, "TEMPORAL_SEMANTICS_UNRESOLVED"
        if len(semantics) == 1:
            semantic = next(iter(semantics))
            return semantic, [item["evidence_id"] for item in explicit], rejected, None

    local = [
        item for item in by_kind.get("LOCAL_TABLE_CONTEXT", [])
        if item.get("semantic_role") in {"AS_OF", "DURATION"}
    ]
    local_as_of = [item for item in local if item.get("semantic_role") == "AS_OF"]
    local_duration = [item for item in local if item.get("semantic_role") == "DURATION"]
    # A local snapshot cue is a row/table exception to a broader duration
    # statement.  This is the same precedence used for balance rows inside
    # cash-flow or movement tables.
    if local_as_of:
        return "AS_OF", [item["evidence_id"] for item in local_as_of], rejected, None
    if local_duration:
        return "DURATION", [item["evidence_id"] for item in local_duration], rejected, None

    scoped = [
        item
        for kind in ("TABLE_TITLE", "STATEMENT_CONTEXT")
        for item in by_kind.get(kind, [])
        if item.get("semantic_role") in {"AS_OF", "DURATION"}
    ]
    semantics = {item["semantic_role"] for item in scoped}
    if len(semantics) == 1:
        return semantics.pop(), [item["evidence_id"] for item in scoped], rejected, None
    if len(semantics) > 1:
        return "AMBIGUOUS", [], rejected, "TEMPORAL_SEMANTICS_UNRESOLVED"
    if "DURATION" in unverified_roles:
        return "AMBIGUOUS", [], rejected, "DURATION_CUE_SCOPE_UNVERIFIED"
    if "AS_OF" in unverified_roles:
        return "AMBIGUOUS", [], rejected, "SNAPSHOT_CUE_SCOPE_UNVERIFIED"
    return "AMBIGUOUS", [], rejected, "TEMPORAL_SEMANTICS_UNRESOLVED"


def _diagnostic_reason(reason: str | None) -> str:
    return {
        "ABSOLUTE_DATE_SEMANTIC_UNRESOLVED": "TEMPORAL_SEMANTICS_UNRESOLVED",
        "ROW_TEMPORAL_SEMANTIC_CONFLICT": "TEMPORAL_SEMANTICS_UNRESOLVED",
        "ABSOLUTE_DATE_DURATION_RANGE_REQUIRED": "RANGE_START_UNVERIFIED",
        "ABSOLUTE_DATE_NOT_NORMALIZED": "OCR_DATE_TOKEN_INVALID",
        "RELATIVE_HEADER_PREVIOUS_PERIOD_UNDEFINED": "RELATIVE_PERIOD_RELATION_UNDEFINED",
        "RELATIVE_HEADER_SEMANTIC_UNSUPPORTED": "HEADER_CONTEXT_INCOMPLETE",
    }.get(str(reason or ""), str(reason or "HEADER_CONTEXT_INCOMPLETE"))


def _scoped_temporal_context(table_region: dict, page_lines: list, source_row: dict | None) -> dict:
    bbox = table_region.get("bbox") or {}
    top = int(bbox.get("top") or 0)
    bottom = int(bbox.get("bottom") or 0)
    left = int(bbox.get("left") or 0)
    right = int(bbox.get("right") or 10**9)
    local_lines = []
    statement_lines = []
    for line in page_lines or []:
        same_horizontal_scope = line.right >= left and line.left <= right
        if same_horizontal_scope and line.bottom <= bottom:
            word_rows = [{
                "text": word.text,
                "left": word.left, "top": word.top,
                "right": word.right, "bottom": word.bottom,
                "token_id": (
                    f"b{word.block_num}_p{word.par_num}_l{word.line_num}_w{word.word_num}"
                    f"_{word.left}_{word.top}"
                ),
            } for word in getattr(line, "words", ())]
            item = {
                "raw_text": line.text,
                "bbox": {"left": line.left, "top": line.top, "right": line.right, "bottom": line.bottom},
                "words": word_rows,
                "temporal_spans": _temporal_spans_from_words(word_rows),
            }
            # Statement titles may occur far above the selected table and are
            # eligible only as duration evidence.  Snapshot evidence remains
            # local so an unrelated note containing "tai ngay" cannot leak
            # into another table on the same page.
            statement_lines.append(item)
            if line.bottom >= max(0, top - 240):
                local_lines.append(item)
    if not local_lines:
        local_lines = [
            {"raw_text": value, "bbox": None}
            for value in table_region.get("candidate_lines") or []
        ]
    if not statement_lines:
        statement_lines = list(local_lines)
    local_folded = "\n".join(
        _normalize_temporal_ocr_text(item["raw_text"]) for item in local_lines
    )
    statement_folded = "\n".join(
        _normalize_temporal_ocr_text(item["raw_text"]) for item in statement_lines
    )
    duration_months = None
    rule = None
    patterns = [
        (12, r"nam tai chinh\s+(ket thuc|cho ky)|cho nam tai chinh"),
        (9, r"(ky|giai doan|luy ke)[^\n]{0,30}(9|chin) thang|\b9 thang\b"),
        (6, r"(ky|giai doan|luy ke)[^\n]{0,30}(6|sau) thang|\b6 thang\b"),
        (3, r"(ky|giai doan)[^\n]{0,30}(3|ba) thang|\b3 thang\b|quy [ivx0-9]+"),
    ]
    local_durations = {
        months for months, pattern in patterns if re.search(pattern, local_folded)
    }
    statement_durations = {
        months for months, pattern in patterns if re.search(pattern, statement_folded)
    }
    matched_durations = local_durations if len(local_durations) == 1 else statement_durations
    if len(matched_durations) == 1:
        duration_months = next(iter(matched_durations))
        rule = (
            f"LOCAL_TABLE_DURATION_{duration_months}_MONTHS"
            if len(local_durations) == 1
            else f"SCOPED_DURATION_{duration_months}_MONTHS"
        )
    row_trace = _row_temporal_semantic(source_row)
    snapshot_context = bool(re.search(
        r"so (cuoi ky|dau ky|dau nam|cuoi nam)|so du (tai ngay|cuoi ky|dau ky)|tai ngay",
        local_folded,
    ))
    local_snapshot_cues = []
    local_duration_cues = []
    absolute_header_month_days = {
        str(candidate.get("normalized") or "")[5:]
        for candidate in table_region.get("period_candidates") or []
        if re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(candidate.get("normalized") or ""))
    }
    for item in local_lines:
        raw = str(item.get("raw_text") or "")
        normalized = _normalize_temporal_ocr_text(raw)
        semantic = _cue_semantic(raw)
        if semantic not in {"AS_OF", "DURATION"}:
            continue
        line_box = _bbox_from(item.get("bbox") or {})
        inside_table = bool(
            line_box and line_box["bottom"] >= top and line_box["top"] <= bottom
        )
        # Snapshot statement dates may be printed immediately above a table.
        # Duration evidence is stricter: a generic page/report title cannot be
        # allowed to turn every note table into a range.
        scope_status = "VERIFIED" if (
            line_box
            and (
                inside_table
                or (
                    semantic == "AS_OF"
                    and line_box["bottom"] >= max(0, top - 240)
                )
            )
        ) else "UNVERIFIED"
        mixed_column_endpoints = (
            semantic == "DURATION" and len(absolute_header_month_days) > 1
        )
        if mixed_column_endpoints:
            # A single duration phrase cannot be broadcast across columns
            # whose endpoints have different month/day values.  Such tables
            # can mix e.g. a six-month current column with a full-year
            # comparative column; column-level scope must be reconstructed.
            scope_status = "UNVERIFIED"
        cue = {
            "raw_text": raw,
            "normalized_text": normalized,
            "bbox": line_box,
            "semantic_role": semantic,
            "scope_status": scope_status,
            "scope": SCOPE_TABLE,
            "scope_rule": (
                "MIXED_COLUMN_ENDPOINTS_REQUIRE_COLUMN_SCOPE"
                if mixed_column_endpoints else (
                    "SOURCE_LINE_INSIDE_E1_TABLE_REGION"
                    if inside_table else "SOURCE_LINE_IN_LOCAL_TABLE_HEADER_WINDOW"
                )
            ),
        }
        if semantic == "AS_OF":
            local_snapshot_cues.append(cue)
        else:
            local_duration_cues.append(cue)
    return {
        **row_trace,
        "local_lines": local_lines,
        "statement_lines": statement_lines,
        "duration_months": duration_months,
        "duration_rule": rule,
        "snapshot_context": snapshot_context,
        "local_snapshot_cues": local_snapshot_cues,
        "local_duration_cues": local_duration_cues,
    }


def _point_period(source_header: dict, rule: str, semantic_trace: dict) -> dict:
    value = str(source_header.get("normalized") or "")
    return {
        "type": "POINT_IN_TIME", "label": value, "date": value,
        "raw_text": source_header.get("raw"), "role": "TABLE_PERIOD",
        "source": "SGSTR_SOURCE_GROUNDED_ABSOLUTE_HEADER",
        "resolution_rule": rule, "semantic_evidence": semantic_trace,
    }


def _range_period(start: str, end: str, source_header: dict, rule: str, evidence: dict) -> dict:
    return {
        "type": "RANGE", "label": f"{start}/{end}", "start": start, "end": end,
        "raw_text": source_header.get("raw"), "role": "TABLE_PERIOD",
        "source": "SGSTR_SOURCE_GROUNDED_ABSOLUTE_HEADER",
        "resolution_rule": rule, "semantic_evidence": evidence,
    }


def _quarter_period(source_header: dict, rule: str, evidence: dict) -> dict | None:
    match = re.fullmatch(
        r"(?P<year>(?:19|20)\d{2})-Q(?P<quarter>[1-4])",
        str(source_header.get("normalized") or ""),
    )
    if not match:
        return None
    year = int(match.group("year"))
    quarter = int(match.group("quarter"))
    start_month = 3 * (quarter - 1) + 1
    end_month = start_month + 2
    start = date(year, start_month, 1).isoformat()
    end = date(year, end_month, calendar.monthrange(year, end_month)[1]).isoformat()
    return _range_period(start, end, source_header, rule, evidence)


def _period_start_from_duration(end_iso: str, months: int) -> str | None:
    try:
        endpoint = date.fromisoformat(end_iso)
    except ValueError:
        return None
    if endpoint.day != calendar.monthrange(endpoint.year, endpoint.month)[1]:
        return None
    absolute_month = endpoint.year * 12 + endpoint.month - months
    start_year, month_zero = divmod(absolute_month, 12)
    return date(start_year, month_zero + 1, 1).isoformat()


def _explicit_start_dates(table_region: dict, expected: int) -> list[str] | None:
    date_re = re.compile(r"(?<!\d)(\d{1,2})[./-](\d{1,2})[./-](\d{4})(?!\d)")
    candidates: list[list[str]] = []
    raw_lines = [str(value) for value in table_region.get("candidate_lines") or []]
    windows = raw_lines + [" ".join(raw_lines[index:index + 3]) for index in range(len(raw_lines))]
    for raw in windows:
        folded = _normalize_temporal_ocr_text(raw)
        if "tu ngay" not in folded:
            continue
        cleaned = re.sub(r"(?<=\d)[Ii](?=[./-])|(?<=[./-])[Ii](?=[./-])", "1", raw)
        cleaned = re.sub(r"(?<!\d)0[rR](?=[./-])|(?<!\d)0[uU](?=[./-])", "01", cleaned)
        cleaned = re.sub(r"(?<!\d)202[,.'`]?[tT](?!\d)", "2024", cleaned)
        dates = []
        for day, month, year in date_re.findall(cleaned):
            try:
                dates.append(date(int(year), int(month), int(day)).isoformat())
            except ValueError:
                continue
        cue_count = len(re.findall(r"\btu ngay\b", folded))
        if len(dates) == expected:
            candidates.append(dates)
        elif cue_count >= expected and len(dates) >= expected * 2:
            candidates.append(dates[:expected])
    unique = {tuple(values) for values in candidates}
    return list(next(iter(unique))) if len(unique) == 1 else None


def load_legacy():
    spec = importlib.util.spec_from_file_location("rq1c_relative_legacy", LEGACY)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load {LEGACY}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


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


def adapt_chunk(chunk: dict) -> dict:
    context = dict(chunk.get("context") or {})
    return {
        "chunk_id": chunk.get("chunk_id"),
        "document_id": chunk.get("document_id"),
        "source_file": chunk.get("source_file"),
        "source_location": {"page": chunk.get("page"), "bbox": context.get("source_bbox")},
        "chunk_type": chunk.get("chunk_type"),
        "text": chunk.get("text"),
        "context": context,
        "document_metadata": chunk.get("document_metadata") or {},
    }


def load_native_geometry(pdf_path: Path, page_number: int) -> dict:
    import pymupdf

    with pymupdf.open(pdf_path) as document:
        page = document.load_page(page_number - 1)
        text = page.get_text("text")
        words, width, height = native_words_from_page(page, 250)
    return {"text": text, "words": [word.to_dict() for word in words], "width": width, "height": height}


def load_page_geometry(
    document_id: str,
    page_number: int,
    split: str,
    pdf_path: Path,
    registered_geometry: Path | None,
) -> tuple[dict, str]:
    if registered_geometry is not None and registered_geometry.exists():
        return json.loads(registered_geometry.read_text(encoding="utf-8")), "REGISTERED_PAGE_GEOMETRY"
    cache_dir = BENCH / "chunking" / split / "ocr_cache" / document_id
    matches = sorted(cache_dir.glob(f"p{page_number:04d}_*.json")) if cache_dir.exists() else []
    if len(matches) == 1:
        return json.loads(matches[0].read_text(encoding="utf-8")), "OCR_CACHE"
    if len(matches) > 1:
        raise RuntimeError(f"Ambiguous OCR cache for {document_id} p{page_number}")
    return load_native_geometry(pdf_path, page_number), "NATIVE_PDF_TEXT"


SOURCE_DATE_RE = re.compile(
    r"(?P<day>0?[1-9]|[12]\d|3[01])\s*(?:[/.-]|\s+thang\s+)"
    r"(?P<month>0?[1-9]|1[0-2])\s*(?:[/.-]|\s+nam\s+)"
    r"(?P<year>(?:19|20)\d{2})",
)


def _fold_source_text(value: str) -> str:
    normalized = unicodedata.normalize("NFD", value.casefold().replace("đ", "d"))
    return "".join(character for character in normalized if unicodedata.category(character) != "Mn")


def _source_dates(value: str) -> list[str]:
    output: list[str] = []
    for match in SOURCE_DATE_RE.finditer(value):
        try:
            parsed = date(
                int(match.group("year")), int(match.group("month")), int(match.group("day")),
            ).isoformat()
        except ValueError:
            continue
        output.append(parsed)
    return output


def load_document_temporal_context(
    pdf_path: Path,
    split: str,
    document_id: str,
    reporting_period_detail: dict | None,
    ocr_cache_dir: Path | None = None,
) -> dict:
    """Extract an opening/comparative balance date from PDF/OCR source only."""
    import pymupdf

    base = dict(reporting_period_detail or {})
    report_end = str(base.get("end") or "")
    page_texts: dict[int, str] = {}
    cache_dir = ocr_cache_dir or (BENCH / "chunking" / split / "ocr_cache" / document_id)
    if cache_dir.exists():
        for path in sorted(cache_dir.glob("p[0-9][0-9][0-9][0-9]_*.json")):
            match = re.match(r"p(\d{4})_", path.name)
            if match:
                page_texts[int(match.group(1))] = str(
                    json.loads(path.read_text(encoding="utf-8")).get("text") or ""
                )
    with pymupdf.open(pdf_path) as document:
        for page_index, page in enumerate(document, 1):
            page_texts.setdefault(page_index, page.get_text("text"))

    candidates: list[tuple[int, str, int, str, str]] = []
    temporal_evidence: list[dict] = []
    if report_end:
        temporal_evidence.append({
            "date": report_end,
            "semantic_role": "REPORTING_END",
            "source_level": "DOCUMENT_METADATA",
            "scope_status": "DOCUMENT_SCOPED",
            "applies_to_statement_section": None,
            "scope_resolution_rule": "DOCUMENT_REPORTING_PERIOD",
        })
    for page_number, raw_text in page_texts.items():
        folded = _fold_source_text(raw_text)
        # Highest-priority source: the comparative-data note explicitly ties
        # a balance-sheet comparison to a financial year end.
        for match in re.finditer(r"so lieu so sanh.{0,2000}", folded, re.DOTALL):
            window = match.group(0)
            section_matches = [
                position for position in (
                    window.find("bang can doi"),
                    window.find("bao cao tinh hinh tai chinh"),
                ) if position >= 0
            ]
            if not section_matches:
                continue
            balance_position = min(section_matches)
            balance_window = window[balance_position:balance_position + 700]
            for value in _source_dates(balance_window):
                if value != report_end and (not report_end or value < report_end):
                    candidates.append((3, value, page_number, "COMPARATIVE_BALANCE_NOTE", match.group(0)))
                    temporal_evidence.append({
                        "date": value,
                        "semantic_role": "COMPARATIVE_AS_OF_DATE",
                        "source_level": "DOCUMENT_NOTE",
                        "source_page": page_number,
                        "scope_status": "STATEMENT_SCOPED",
                        "applies_to_statement_section": "FINANCIAL_POSITION",
                        "scope_evidence_text": raw_text[match.start():match.end()],
                        "scope_evidence_bbox": None,
                        "scope_evidence_token_ids": [],
                        "scope_resolution_rule": "COMPARATIVE_NOTE_NAMES_FINANCIAL_POSITION_STATEMENT",
                    })
        # A paired source expression is required. Merely searching near the
        # statement title can capture unrelated regulation/signature dates.
        date_text = (
            r"(?:0?[1-9]|[12]\d|3[01])\s*(?:[/.-]|\s+thang\s+)"
            r"(?:0?[1-9]|1[0-2])\s*(?:[/.-]|\s+nam\s+)(?:19|20)\d{2}"
        )
        pair_pattern = rf"tai ngay\s+{date_text}.{{0,100}}?va\s+(?:tai\s+)?ngay\s+{date_text}"
        for match in re.finditer(pair_pattern, folded, re.DOTALL):
            values = _source_dates(match.group(0))
            if len(values) != 2 or report_end not in values:
                continue
            other = values[1] if values[0] == report_end else values[0]
            if other != report_end and other <= report_end:
                candidates.append((2, other, page_number, "FINANCIAL_POSITION_DATE_PAIR", match.group(0)))
                temporal_evidence.append({
                    "date": other,
                    "semantic_role": "COMPARATIVE_AS_OF_DATE",
                    "source_level": "DOCUMENT_DATE_PAIR",
                    "source_page": page_number,
                    "scope_status": "PAGE_SCOPED",
                    "applies_to_statement_section": "FINANCIAL_POSITION",
                    "scope_evidence_text": raw_text[match.start():match.end()],
                    "scope_evidence_bbox": None,
                    "scope_evidence_token_ids": [],
                    "scope_resolution_rule": "EXPLICIT_AS_OF_DATE_PAIR",
                })
        # Lowest-priority fallback: an explicitly printed fiscal-year start.
        fiscal = re.search(
            r"(?:nien do|nam) ke toan.{0,160}?bat dau tu ngay\s+"
            r"(?P<day>0?[1-9]|[12]\d|3[01])\s*/\s*(?P<month>0?[1-9]|1[0-2])",
            folded,
            re.DOTALL,
        )
        if fiscal and report_end:
            value = f"{date.fromisoformat(report_end).year:04d}-{int(fiscal.group('month')):02d}-{int(fiscal.group('day')):02d}"
            candidates.append((1, value, page_number, "FISCAL_CALENDAR_START", fiscal.group(0)))

    if candidates:
        highest_priority = max(item[0] for item in candidates)
        strongest = [item for item in candidates if item[0] == highest_priority]
        values = Counter(item[1] for item in strongest)
        most_common = values.most_common()
        if most_common and (len(most_common) == 1 or most_common[0][1] > most_common[1][1]):
            selected_value = most_common[0][0]
            selected = next(item for item in strongest if item[1] == selected_value)
            base["opening_balance_date"] = selected_value
            base["opening_balance_source"] = {
                "source": selected[3], "source_page": selected[2],
                "candidate_count": values[selected_value],
                "scope_evidence_text": selected[4],
            }
        elif len({item[1] for item in strongest}) == 1:
            selected = strongest[0]
            base["opening_balance_date"] = selected[1]
            base["opening_balance_source"] = {
                "source": selected[3], "source_page": selected[2],
                "candidate_count": len(strongest),
                "scope_evidence_text": selected[4],
            }
        else:
            base["opening_balance_status"] = "AMBIGUOUS_SOURCE_DATES"
    base["temporal_evidence_candidates"] = temporal_evidence
    base["begin_period_candidates"] = collect_comparative_evidence(page_texts, _source_dates)
    base["begin_period_primary_pairs"] = amount_pairs(
        line for text in page_texts.values() if primary_statement_text(text)
        for line in text.splitlines()
    )
    return base


def _source_statement_section(page_text: str, table_region: dict | None) -> tuple[str | None, dict]:
    """Verify statement semantics from source text, not extracted metadata."""
    folded = _fold_source_text(page_text)
    title = _fold_source_text(str((table_region or {}).get("title") or ""))
    combined = f"{title}\n{folded}"
    if "bao cao tinh hinh tai chinh" in combined or "bang can doi" in combined:
        return "FINANCIAL_POSITION", {
            "source_level": "PAGE_OR_TABLE_SOURCE",
            "scope_evidence_text": page_text[:2000],
            "scope_resolution_rule": "SOURCE_STATEMENT_TITLE",
        }
    if "bao cao luu chuyen tien" in combined:
        return "CASH_FLOW", {
            "source_level": "PAGE_OR_TABLE_SOURCE",
            "scope_evidence_text": page_text[:2000],
            "scope_resolution_rule": "SOURCE_STATEMENT_TITLE",
        }
    if "bao cao ket qua" in combined or "ket qua hoat dong" in combined:
        return "INCOME_STATEMENT", {
            "source_level": "PAGE_OR_TABLE_SOURCE",
            "scope_evidence_text": page_text[:2000],
            "scope_resolution_rule": "SOURCE_STATEMENT_TITLE",
        }
    # A paired balance header is itself table-scoped source evidence of
    # snapshot semantics, even when a note page does not repeat the statement
    # title. This does not use extracted statement_type.
    semantics = {
        str(item.get("relative_semantic") or "")
        for item in (table_region or {}).get("period_candidates") or []
    }
    if "END_PERIOD" in semantics and semantics.intersection({
        "BEGIN_YEAR", "BEGIN_PERIOD", "PRIOR_YEAR_END",
    }):
        return "FINANCIAL_POSITION", {
            "source_level": "TABLE_HEADER",
            "scope_evidence_text": " | ".join(
                str(item.get("raw") or "")
                for item in (table_region or {}).get("period_candidates") or []
            ),
            "scope_resolution_rule": "SOURCE_SNAPSHOT_HEADER_PAIR",
        }
    return None, {}


def _page_as_of_dates(page_text: str) -> list[dict]:
    folded = _fold_source_text(page_text)
    output: list[dict] = []
    for match in re.finditer(r"tai ngay.{0,100}", folded, re.DOTALL):
        values = _source_dates(match.group(0))
        for value in values:
            output.append({
                "date": value,
                "semantic_role": "TABLE_AS_OF_DATE",
                "source_level": "PAGE_CONTEXT",
                "scope_status": "PAGE_SCOPED",
                "scope_evidence_text": page_text[match.start():match.end()],
                "scope_evidence_bbox": None,
                "scope_evidence_token_ids": [],
                "scope_resolution_rule": "EXPLICIT_PAGE_AS_OF_DATE",
            })
    return output


def _period_from_region_header(header: dict) -> dict | None:
    normalized = str(header.get("normalized") or "")
    raw = str(header.get("raw") or normalized)
    if header.get("period_type") == "POINT_IN_TIME" and len(normalized) == 10:
        return {
            "type": "POINT_IN_TIME", "label": normalized, "date": normalized,
            "raw_text": raw, "role": "TABLE_PERIOD", "source": "PDF_RELATIVE_TABLE_HEADER",
        }
    if header.get("period_type") == "PERIOD_RANGE" and "/" in normalized:
        start, end = normalized.split("/", 1)
        return {
            "type": "RANGE", "label": normalized, "start": start, "end": end,
            "raw_text": raw, "role": "TABLE_PERIOD", "source": "PDF_RELATIVE_TABLE_HEADER",
        }
    return None


def _shift_year(iso_date: str, years: int) -> str | None:
    try:
        return date.fromisoformat(iso_date).replace(
            year=date.fromisoformat(iso_date).year + years,
        ).isoformat()
    except ValueError:
        # A leap-day mapping is not source-unique. Selective recovery abstains.
        return None


def _shift_fiscal_year_date(value: date, years: int) -> date | None:
    """Shift a fiscal-calendar date without subtracting a fixed 365 days."""
    target_year = value.year + years
    try:
        return value.replace(year=target_year)
    except ValueError:
        if value.month == 2 and value.day == 29:
            return date(target_year, 2, 28)
        return None


def _previous_fiscal_period(
    start: str,
    end: str,
    reporting_period_detail: dict,
) -> tuple[tuple[str, str] | None, str]:
    """Return the same fiscal interval one year earlier when verifiable."""
    try:
        current_start = date.fromisoformat(start)
        current_end = date.fromisoformat(end)
    except ValueError:
        return None, "RELATIVE_HEADER_REPORTING_CONTEXT_MISSING"
    if current_end < current_start:
        return None, "RELATIVE_HEADER_REPORTING_CONTEXT_INVALID"

    fiscal_start_raw = str(reporting_period_detail.get("fiscal_year_start") or "")
    if reporting_period_detail.get("fiscal_year_calendar") is False and not fiscal_start_raw:
        return None, "RELATIVE_HEADER_FISCAL_CALENDAR_UNVERIFIED"
    if fiscal_start_raw:
        try:
            fiscal_anchor = date.fromisoformat(fiscal_start_raw)
        except ValueError:
            return None, "RELATIVE_HEADER_FISCAL_CALENDAR_UNVERIFIED"
    else:
        fiscal_anchor = date(current_end.year, 1, 1)
    next_anchor = _shift_fiscal_year_date(fiscal_anchor, 1)
    if not next_anchor or not (fiscal_anchor <= current_end < next_anchor):
        return None, "RELATIVE_HEADER_FISCAL_CALENDAR_UNVERIFIED"

    prior_start = _shift_fiscal_year_date(current_start, -1)
    prior_end = _shift_fiscal_year_date(current_end, -1)
    if not prior_start or not prior_end:
        return None, "RELATIVE_HEADER_YEAR_SHIFT_AMBIGUOUS"
    prior_anchor = _shift_fiscal_year_date(fiscal_anchor, -1)
    if not prior_anchor or prior_end < prior_start:
        return None, "RELATIVE_HEADER_DURATION_MISMATCH"
    current_offsets = (
        (current_start - fiscal_anchor).days,
        (current_end - fiscal_anchor).days,
    )
    prior_offsets = (
        (prior_start - prior_anchor).days,
        (prior_end - prior_anchor).days,
    )
    if any(abs(left - right) > 1 for left, right in zip(current_offsets, prior_offsets)):
        return None, "RELATIVE_HEADER_DURATION_MISMATCH"
    return (prior_start.isoformat(), prior_end.isoformat()), "RESOLVED"


def _verified_relative_table_period_context(
    reporting_period_detail: dict | None,
    source_section: str | None,
    header_paths: list[dict],
    region_periods: list[dict],
    section_trace: dict,
) -> dict:
    """Bind reporting metadata to one verified flow-table sibling group."""
    detail = reporting_period_detail or {}
    semantics = [str(item.get("relative_semantic") or "") for item in region_periods]
    current_ordinals = [index for index, value in enumerate(semantics) if value == "CURRENT_PERIOD"]
    previous_ordinals = [index for index, value in enumerate(semantics) if value == "PREVIOUS_PERIOD"]
    pair_ordinals = current_ordinals + previous_ordinals
    paths = [header_paths[index] for index in pair_ordinals if index < len(header_paths)]
    valid_pair = (
        len(current_ordinals) == 1
        and len(previous_ordinals) == 1
        and len(paths) == 2
        and all(path.get("relationship_status") == "VERIFIED" for path in paths)
        and len({path.get("source_column_ordinal") for path in paths}) == 2
    )
    scoped_flow = (
        source_section in {"INCOME_STATEMENT", "CASH_FLOW"}
        and bool(section_trace.get("scope_resolution_rule"))
    )
    start = str(detail.get("start") or "")
    end = str(detail.get("end") or "")
    try:
        valid_dates = date.fromisoformat(start) <= date.fromisoformat(end)
    except ValueError:
        valid_dates = False
    return {
        "start": start,
        "end": end,
        "scope_status": "VERIFIED" if valid_pair and scoped_flow and valid_dates else "UNVERIFIED",
        "source_level": "SOURCE_STATEMENT_SCOPE_PLUS_REPORTING_METADATA",
        "scope_resolution_rule": section_trace.get("scope_resolution_rule"),
        "statement_section": source_section,
        "current_column_ordinal": current_ordinals[0] if len(current_ordinals) == 1 else None,
        "previous_column_ordinal": previous_ordinals[0] if len(previous_ordinals) == 1 else None,
        "header_path_ids": [path.get("path_id") for path in paths],
        "pair_complete": valid_pair,
        "duration_compatible": valid_pair,
    }


def resolve_relative_period(
    header: dict,
    reporting_period_detail: dict | None,
    statement_type: str | None,
    source_context: dict | None = None,
) -> tuple[dict | None, str]:
    """Resolve a source-visible relative header inside SG-STR.

    This is deliberately separate from chunking. It uses only the raw header,
    the source-derived document period and table semantics; it never reads
    query or Gold fields. Ambiguous relations return a reason for ABSTAIN.
    """
    semantic = str(header.get("relative_semantic") or "")
    detail = reporting_period_detail or {}
    table_period_context = (source_context or {}).get("table_period_context") or {}
    strict_relative_relation = bool((source_context or {}).get("strict_relative_relation"))
    if (
        semantic == "PREVIOUS_PERIOD"
        and strict_relative_relation
        and table_period_context.get("scope_status") != "VERIFIED"
    ):
        return None, "RELATIVE_PERIOD_RELATION_UNDEFINED"
    if (
        semantic == "CURRENT_PERIOD"
        and strict_relative_relation
        and table_period_context.get("scope_status") != "VERIFIED"
    ):
        return None, "RELATIVE_PERIOD_TABLE_SCOPE_UNVERIFIED"
    period_basis = (
        table_period_context
        if strict_relative_relation and semantic in {"CURRENT_PERIOD", "PREVIOUS_PERIOD"}
        else detail
    )
    start = str(period_basis.get("start") or "")
    end = str(period_basis.get("end") or "")
    try:
        start_date = date.fromisoformat(start)
        end_date = date.fromisoformat(end)
    except ValueError:
        return None, "RELATIVE_HEADER_REPORTING_CONTEXT_MISSING"
    if end_date < start_date:
        return None, "RELATIVE_HEADER_REPORTING_CONTEXT_INVALID"

    raw = str(header.get("raw") or semantic)
    source = "SGSTR_SOURCE_GROUNDED_RELATIVE_HEADER"
    source_context = source_context or {}
    source_section = source_context.get("source_statement_section")
    page_as_of = source_context.get("page_as_of_dates") or []
    source_evidence = detail.get("temporal_evidence_candidates") or []
    sibling_semantics = set(source_context.get("sibling_relative_semantics") or [])
    header_path = source_context.get("current_header_path") or {}

    def point(value: str, rule: str) -> tuple[dict, str]:
        return ({
            "type": "POINT_IN_TIME", "label": value, "date": value,
            "raw_text": raw, "role": "TABLE_PERIOD", "source": source,
            "resolution_rule": rule,
        }, "RESOLVED")

    def period_range(first: str, last: str, rule: str) -> tuple[dict, str]:
        return ({
            "type": "RANGE", "label": f"{first}/{last}",
            "start": first, "end": last, "raw_text": raw,
            "role": "TABLE_PERIOD", "source": source,
            "resolution_rule": rule,
        }, "RESOLVED")

    if semantic == "END_PERIOD":
        local_dates = sorted({item.get("date") for item in page_as_of if item.get("date")})
        if len(local_dates) == 1:
            result, status = point(local_dates[0], "R1_EXPLICIT_TABLE_AS_OF_DATE")
            result["temporal_evidence"] = page_as_of
            return result, status
        if len(local_dates) > 1:
            if source_section == "FINANCIAL_POSITION" and end in local_dates:
                result, status = point(end, "R1_SCOPED_REPORTING_END_LOCAL_MATCH")
                result["temporal_evidence"] = [{
                    "date": end,
                    "semantic_role": "TABLE_AS_OF_DATE",
                    "source_level": "PAGE_CONTEXT_AND_DOCUMENT_METADATA",
                    "scope_status": "TABLE_APPLICABLE",
                    "scope_resolution_rule": "REPORT_END_MATCHES_ONE_LOCAL_DATE",
                    "non_applicable_page_dates": [value for value in local_dates if value != end],
                    "non_applicable_status": "DOCUMENT_DATE_NOT_APPLICABLE_TO_TABLE",
                }]
                return result, status
            return None, "TABLE_AS_OF_DATE_CONFLICT"
        if source_section == "FINANCIAL_POSITION":
            result, status = point(end, "R1_SCOPED_REPORTING_END")
            result["temporal_evidence"] = [{
                "date": end,
                "semantic_role": "REPORTING_END",
                "source_level": "DOCUMENT_METADATA",
                "scope_status": "TABLE_APPLICABLE",
                "scope_resolution_rule": "SOURCE_FINANCIAL_POSITION_SECTION",
            }]
            return result, status
        # Preserve direct-call compatibility. Full inference supplies source
        # context and therefore cannot use this unscoped fallback.
        if not source_context:
            return point(end, "R1_END_OF_REPORTING_PERIOD")
        return None, "TABLE_AS_OF_DATE_MISSING"
    if semantic == "BEGIN_YEAR":
        # Source-grounded hierarchy for "Số đầu năm":
        #   1. a comparative/as-of date explicitly verified elsewhere in the PDF;
        #   2. a verified fiscal-year start;
        #   3. 01-01 of the reporting year for a calendar fiscal year.
        # The lexical meaning of the relative header must not override a more
        # specific source statement about the effective date of the balance.
        comparative_date = str(detail.get("opening_balance_date") or "")
        try:
            date.fromisoformat(comparative_date)
        except ValueError:
            comparative_date = ""
        if comparative_date:
            return point(
                comparative_date,
                "R2_VERIFIED_COMPARATIVE_AS_OF_DATE",
            )
        if detail.get("opening_balance_status") == "AMBIGUOUS_SOURCE_DATES":
            return None, "RELATIVE_HEADER_COMPARATIVE_DATE_AMBIGUOUS"

        # reporting_period.start is not used here: a Q2/H1 start is not
        # necessarily the start of the entity's fiscal year.
        source_date = str(detail.get("fiscal_year_start") or "")
        try:
            date.fromisoformat(source_date)
        except ValueError:
            source_date = ""
        if source_date:
            return point(source_date, "R2_VERIFIED_FISCAL_YEAR_START")
        if detail.get("fiscal_year_calendar") is False:
            return None, "RELATIVE_HEADER_NON_CALENDAR_FISCAL_START_UNVERIFIED"
        fiscal_year = int(detail.get("year") or end_date.year)
        return point(f"{fiscal_year:04d}-01-01", "R2_CALENDAR_FISCAL_YEAR_START")
    if semantic == "BEGIN_PERIOD":
        if source_section != "FINANCIAL_POSITION":
            return None, "SNAPSHOT_DATE_SCOPE_AMBIGUOUS"
        scoped = [
            item for item in source_evidence
            if item.get("semantic_role") == "COMPARATIVE_AS_OF_DATE"
            and item.get("applies_to_statement_section") == "FINANCIAL_POSITION"
            and item.get("scope_status") in {"STATEMENT_SCOPED", "PAGE_SCOPED"}
            and item.get("date")
        ]
        dates = sorted({item["date"] for item in scoped})
        if len(dates) == 1:
            result, status = point(dates[0], "R3_VERIFIED_COMPARATIVE_AS_OF_DATE")
            result["temporal_evidence"] = scoped
            return result, status
        if len(dates) > 1:
            return None, "TABLE_AS_OF_DATE_CONFLICT"
        comparative_date = str(detail.get("opening_balance_date") or "")
        comparative_source = detail.get("opening_balance_source") or {}
        if comparative_date and comparative_source.get("source") in {
            "COMPARATIVE_BALANCE_NOTE", "FINANCIAL_POSITION_DATE_PAIR",
        }:
            result, status = point(comparative_date, "R3_VERIFIED_COMPARATIVE_AS_OF_DATE")
            result["temporal_evidence"] = [comparative_source]
            return result, status
        # For a verified financial-position table with one explicit local
        # as-of date, the comparison/opening balance is the preceding fiscal
        # year end. This is not the reporting-period start (for example Q2
        # must not become 01-04). Non-calendar fiscal years remain selective.
        local_dates = sorted({item.get("date") for item in page_as_of if item.get("date")})
        if len(local_dates) == 1 and detail.get("fiscal_year_calendar") is not False:
            try:
                local_date = date.fromisoformat(local_dates[0])
                prior_year_end = date(local_date.year, 1, 1) - timedelta(days=1)
            except ValueError:
                pass
            else:
                result, status = point(
                    prior_year_end.isoformat(),
                    "R3_VERIFIED_FINANCIAL_POSITION_PRIOR_YEAR_END",
                )
                result["temporal_evidence"] = page_as_of
                return result, status
        return None, "COMPARATIVE_AS_OF_DATE_MISSING"
    if semantic == "PRIOR_YEAR_END":
        verified_start = str(detail.get("fiscal_year_start") or "")
        try:
            prior_end = date.fromisoformat(verified_start) - timedelta(days=1)
            return point(prior_end.isoformat(), "R8_VERIFIED_PREVIOUS_FISCAL_YEAR_END")
        except ValueError:
            pass
        if detail.get("fiscal_year_calendar") is False:
            return None, "RELATIVE_HEADER_NON_CALENDAR_FISCAL_END_UNVERIFIED"
        fiscal_year = int(detail.get("year") or end_date.year)
        return point(
            f"{fiscal_year - 1:04d}-12-31",
            "R8_CALENDAR_PREVIOUS_FISCAL_YEAR_END",
        )
    if semantic == "CURRENT_PERIOD":
        # Only a statement family verified from the PDF source may block a
        # duration interpretation. Extracted statement_type is retained for
        # audit/support but is not a hard inference condition.
        if source_section == "FINANCIAL_POSITION":
            return None, "RELATIVE_HEADER_POINT_RANGE_SEMANTICS_CONFLICT"
        if strict_relative_relation and table_period_context.get("scope_status") != "VERIFIED":
            return None, "RELATIVE_PERIOD_TABLE_SCOPE_UNVERIFIED"
        return period_range(start, end, "R4_CURRENT_REPORTING_PERIOD")
    if semantic == "SAME_PERIOD_PREVIOUS_YEAR":
        prior_start = _shift_year(start, -1)
        prior_end = _shift_year(end, -1)
        if prior_start and prior_end:
            return period_range(prior_start, prior_end, "R5_SAME_PERIOD_PREVIOUS_YEAR")
        return None, "RELATIVE_HEADER_YEAR_SHIFT_AMBIGUOUS"
    if semantic == "PREVIOUS_PERIOD":
        # The relation is valid only when a verified current-period sibling
        # exists in the same composed table header. "Năm trước" alone is not
        # sufficient evidence.
        if (
            "CURRENT_PERIOD" not in sibling_semantics
            or header_path.get("relationship_status") != "VERIFIED"
            or source_section not in {"INCOME_STATEMENT", "CASH_FLOW"}
            or (
                strict_relative_relation
                and (
                    table_period_context.get("scope_status") != "VERIFIED"
                    or not table_period_context.get("pair_complete")
                    or not table_period_context.get("duration_compatible")
                )
            )
        ):
            return None, "RELATIVE_PERIOD_RELATION_UNDEFINED"
        prior, prior_status = _previous_fiscal_period(start, end, detail)
        if not prior:
            return None, prior_status
        prior_start, prior_end = prior
        result, status = period_range(
            prior_start, prior_end,
            "R9_VERIFIED_CURRENT_PREVIOUS_PERIOD_RELATION",
        )
        result["temporal_evidence"] = [{
            "semantic_role": "COMPARATIVE_RELATION",
            "relation": "SAME_PERIOD_PREVIOUS_YEAR",
            "source_level": "SCOPED_HEADER_COMPOSITION",
            "scope_status": "TABLE_APPLICABLE",
            "header_path_id": header_path.get("path_id"),
            "table_period_context": table_period_context,
            "sibling_relative_semantics": sorted(sibling_semantics),
        }]
        return result, status
    return None, "HEADER_CONTEXT_INCOMPLETE"


def enrich_relative_parent_evidence(
    e2: dict,
    table_region: dict | None,
    legacy,
    reporting_period_detail: dict | None = None,
    statement_type: str | None = None,
    page_text: str = "",
    *,
    change_level: str = "BASELINE",
    page_lines: list | None = None,
    source_row: dict | None = None,
    page_number: int | None = None,
) -> dict:
    """Resolve relative semantics and publish mappings atomically."""
    recoverable_status = (
        e2.get("status") == "PASS"
        or (
            e2.get("status") == "FAIL"
            and e2.get("failure_reason") == "TEMPORAL_HYPOTHESIS_INCOMPLETE"
            and e2.get("alignment_evidence")
        )
    )
    if not recoverable_status or not table_region:
        return e2
    region_periods = table_region.get("period_candidates") or []
    original_evidence = e2.get("alignment_evidence") or []
    evidence = copy.deepcopy(original_evidence)
    if len(region_periods) != len(evidence):
        return e2
    source_section, section_trace = _source_statement_section(page_text, table_region)
    source_context = {
        "source_statement_section": source_section,
        "source_statement_trace": section_trace,
        "page_as_of_dates": _page_as_of_dates(page_text),
        "extracted_statement_type": statement_type,
    }
    semantic_context = _scoped_temporal_context(table_region, page_lines or [], source_row)
    config = E2_CONFIGS[change_level]
    reconstructed_parents = _reconstruct_composite_parents(
        region_periods, semantic_context, table_region,
        require_inside_table=config.parent_inside_table,
    )
    header_paths = _compose_scoped_header_paths(
        region_periods, reconstructed_parents, table_region,
    )
    table_period_context = _verified_relative_table_period_context(
        reporting_period_detail,
        source_section,
        header_paths,
        region_periods,
        section_trace,
    )
    explicit_starts = (
        _explicit_start_dates(table_region, len(evidence))
        if config.explicit_starts else None
    )
    hypotheses: list[dict] = []
    resolved_periods: list[dict] = []
    for index, (item, source_header) in enumerate(zip(evidence, region_periods, strict=True)):
        value_index = int(item.get("value_index", index))
        item["header_path_id"] = header_paths[index].get("path_id")
        item["source_column_ordinal"] = index
        value_context = _build_temporal_evidence_context(
            value_index=value_index,
            item=item,
            source_header=source_header,
            parent=reconstructed_parents[index],
            semantic_context=semantic_context,
            table_region=table_region,
            source_section=source_section,
            section_trace=section_trace,
            page_number=page_number,
            include_local_cues=config.local_cues,
        )
        direct_period = item.get("period")
        resolution_status = "LEGACY_ABSOLUTE_HEADER"
        if source_header.get("relative_semantic"):
            relative_source_context = dict(source_context)
            relative_source_context.update({
                "sibling_relative_semantics": [
                    candidate.get("relative_semantic")
                    for candidate in region_periods
                    if candidate.get("relative_semantic")
                ],
                "current_header_path": header_paths[index],
                "table_period_context": table_period_context,
                "strict_relative_relation": True,
            })
            begin_period_trace = None
            if source_header.get("relative_semantic") == "BEGIN_PERIOD":
                detail = reporting_period_detail or {}
                path = header_paths[index]
                target = build_target(
                    page_number, value_index, path, page_text, table_region,
                    semantic_context.get("local_lines") or [], detail.get("begin_period_primary_pairs") or set(),
                )
                scoped = apply_source_scope(detail.get("begin_period_candidates") or [], target)
                scoped.extend(direct_column_evidence(path, target, _source_dates))
                direct_period, resolution_status, begin_period_trace = resolve_begin_period(
                    scoped, target, path.get("child_header") or {},
                )
            else:
                direct_period, resolution_status = resolve_relative_period(
                    source_header, reporting_period_detail, statement_type,
                    relative_source_context if config.relative_source_context else source_context,
                )
            hypotheses.append({
                "value_index": value_index,
                "relative_semantic": source_header.get("relative_semantic"),
                "candidate_period": direct_period,
                "resolution_status": resolution_status,
                "temporal_evidence_context": value_context,
            })
            if begin_period_trace is not None:
                hypotheses[-1]["begin_period_evidence_trace"] = begin_period_trace
            if direct_period is None:
                failed = copy.deepcopy(e2)
                failed["status"] = "FAIL"
                failed["failure_reason"] = resolution_status
                failed["column_periods"] = []
                failed["canonical_period_keys"] = []
                failed["alignment_evidence"] = copy.deepcopy(original_evidence)
                for published in failed["alignment_evidence"]:
                    published["period"] = None
                    published["published_period"] = None
                failed["temporal_resolution_audit"] = {
                    "status": "FAIL",
                    "source_statement_section": source_section,
                    "source_statement_trace": section_trace,
                    "page_as_of_dates": source_context["page_as_of_dates"],
                    "hypotheses": hypotheses,
                    "scoped_header_paths": header_paths,
                    "failure_reason": resolution_status,
                }
                return failed
            item["period"] = direct_period
            item["published_period"] = direct_period
            item["parent_header"] = None
            item["child_header"].update({
                "normalized": source_header.get("normalized"),
                "period_type": source_header.get("period_type"),
                "resolution_source": source_header.get("resolution_source"),
                "relative_semantic": source_header.get("relative_semantic"),
                "sgstr_resolution_rule": direct_period.get("resolution_rule"),
            })
        elif config.resolver == "SEMANTIC":
            semantic, used_ids, rejected, semantic_failure = _resolve_temporal_semantic(value_context)
            value_context["used_evidence_ids"] = used_ids
            value_context["rejected_evidence"] = rejected
            normalized = str(source_header.get("normalized") or "")
            period_type = str(source_header.get("period_type") or "")
            normalized_date = ""
            try:
                normalized_date = date.fromisoformat(normalized).isoformat()
            except ValueError:
                pass

            if semantic_failure:
                direct_period = None
                resolution_status = semantic_failure
            elif semantic == "AS_OF":
                if not normalized_date:
                    direct_period = None
                    resolution_status = "OCR_DATE_TOKEN_INVALID"
                else:
                    direct_period = _point_period(
                        source_header, "SEMANTIC_V1_VERIFIED_AS_OF", value_context,
                    )
                    resolution_status = "RESOLVED"
            elif semantic == "DURATION":
                quarter_period = (
                    _quarter_period(
                        source_header,
                        "SEMANTIC_V2_EXPLICIT_QUARTER_HEADER",
                        value_context,
                    )
                    if config.explicit_quarter and period_type == "QUARTER"
                    else None
                )
                # An already parsed range is accepted only after DURATION has
                # independently been source-verified.
                if quarter_period is not None:
                    direct_period = quarter_period
                    resolution_status = "RESOLVED"
                elif (
                    isinstance(direct_period, dict)
                    and direct_period.get("type") == "RANGE"
                    and direct_period.get("start")
                    and direct_period.get("end")
                ):
                    direct_period = copy.deepcopy(direct_period)
                    direct_period["resolution_rule"] = "SEMANTIC_V1_VERIFIED_EXPLICIT_RANGE"
                    direct_period["semantic_evidence"] = value_context
                    resolution_status = "RESOLVED"
                elif not normalized_date:
                    direct_period = None
                    resolution_status = (
                        "HEADER_CONTEXT_INCOMPLETE"
                        if period_type not in {"POINT_IN_TIME", "PERIOD_RANGE"}
                        else "OCR_DATE_TOKEN_INVALID"
                    )
                else:
                    start = explicit_starts[index] if explicit_starts else None
                    rule = "SEMANTIC_V1_UNIQUE_SAME_COLUMN_START_END"
                    if not start and semantic_context.get("duration_months"):
                        start = _period_start_from_duration(
                            normalized_date, int(semantic_context["duration_months"]),
                        )
                        rule = "SEMANTIC_V1_SCOPED_DURATION_ENDPOINT"
                    if start and start < normalized_date:
                        direct_period = _range_period(
                            start, normalized_date, source_header, rule, value_context,
                        )
                        resolution_status = "RESOLVED"
                    else:
                        direct_period = None
                        resolution_status = "RANGE_START_UNVERIFIED"
            else:
                direct_period = None
                resolution_status = "TEMPORAL_SEMANTICS_UNRESOLVED"

            hypotheses.append({
                "value_index": value_index,
                "absolute_date": normalized_date or None,
                "candidate_period": direct_period,
                "resolution_status": resolution_status,
                "resolved_semantic": semantic,
                "temporal_evidence_context": value_context,
            })
            if direct_period is not None:
                item["period"] = direct_period
                item["published_period"] = direct_period
            else:
                item["period"] = None
                item["published_period"] = None
        elif direct_period is None and config.resolver == "SCOPED_RULES":
            normalized = str(source_header.get("normalized") or "")
            try:
                date.fromisoformat(normalized)
            except ValueError:
                resolution_status = "ABSOLUTE_DATE_NOT_NORMALIZED"
            else:
                row_semantic = semantic_context["row_temporal_semantic"]
                duration_months = semantic_context.get("duration_months")
                # A source-row cue is the narrowest applicable evidence. It
                # may override a broader table cue in a movement table.
                if row_semantic == "CONFLICT":
                    resolution_status = "ROW_TEMPORAL_SEMANTIC_CONFLICT"
                elif row_semantic == "POINT_IN_TIME":
                    direct_period = _point_period(
                        source_header, "A_EXPLICIT_SOURCE_ROW_SNAPSHOT", semantic_context,
                    )
                    resolution_status = "RESOLVED"
                elif row_semantic == "RANGE":
                    resolution_status = "RANGE_START_UNVERIFIED"
                elif explicit_starts:
                    start = explicit_starts[index]
                    if start < normalized:
                        direct_period = _range_period(
                            start, normalized, source_header,
                            "B_UNIQUE_SAME_COLUMN_START_END", semantic_context,
                        )
                        resolution_status = "RESOLVED"
                    else:
                        resolution_status = "RANGE_START_END_ORDER_INVALID"
                elif duration_months:
                    if config.duration_endpoint:
                        start = _period_start_from_duration(normalized, int(duration_months))
                        if start:
                            direct_period = _range_period(
                                start, normalized, source_header,
                                "C_SCOPED_DURATION_ENDPOINT", semantic_context,
                            )
                            resolution_status = "RESOLVED"
                        else:
                            resolution_status = "RANGE_START_UNVERIFIED"
                    else:
                        resolution_status = "ABSOLUTE_DATE_DURATION_RANGE_REQUIRED"
                elif semantic_context.get("snapshot_context") or source_section == "FINANCIAL_POSITION":
                    direct_period = _point_period(
                        source_header, "A_SCOPED_SOURCE_SNAPSHOT", semantic_context,
                    )
                    resolution_status = "RESOLVED"
                else:
                    resolution_status = "ABSOLUTE_DATE_SEMANTIC_UNRESOLVED"
            hypotheses.append({
                "value_index": item.get("value_index", index),
                "absolute_date": normalized or None,
                "candidate_period": direct_period,
                "resolution_status": resolution_status,
                "row_label_raw": semantic_context.get("row_label_raw"),
                "row_label_bbox": semantic_context.get("row_label_bbox"),
                "row_temporal_cue": semantic_context.get("row_temporal_cue"),
                "row_temporal_semantic": semantic_context.get("row_temporal_semantic"),
                "row_scope_status": semantic_context.get("row_scope_status"),
                "semantic_resolution_rule": direct_period.get("resolution_rule") if direct_period else None,
            })
            if direct_period is not None:
                item["period"] = direct_period
                item["published_period"] = direct_period
        elif direct_period is not None:
            item["published_period"] = direct_period
        resolved_periods.append(direct_period)
        reconstructed = reconstructed_parents[index]
        # A CURRENT/PREVIOUS relationship is resolved from the verified
        # sibling header path and statement-local temporal context.  Do not
        # attach a partially reconstructed duration parent to these relative
        # children: doing so would incorrectly route an otherwise valid
        # relationship through C8 parent-group coverage.
        if not reconstructed or source_header.get("relative_semantic"):
            continue
        parent_box = reconstructed.get("bbox") or {}
        item["parent_header"] = {
            "raw": reconstructed.get("raw_text"),
            "semantic": source_header.get("relative_semantic"),
            "quarter": None,
            "left": parent_box.get("left"),
            "top": parent_box.get("top"),
            "right": parent_box.get("right"),
            "bottom": parent_box.get("bottom"),
            "scope_bbox": parent_box,
            "scope_verified": bool(reconstructed.get("scope_verified")),
            "scope_source": reconstructed.get("scope_rule"),
            "scope_type": reconstructed.get("scope"),
            "covered_column_ordinals": reconstructed.get("covered_column_ordinals"),
            "expected_child_ordinals": reconstructed.get("expected_child_ordinals"),
            "expected_membership_source": reconstructed.get("expected_membership_source"),
            "expected_membership_evidence_ids": reconstructed.get(
                "expected_membership_evidence_ids"
            ) or [],
            "expected_membership_verification_status": reconstructed.get(
                "expected_membership_verification_status", "UNVERIFIED"
            ),
            "coverage_evidence_ids": reconstructed.get("coverage_evidence_ids") or [],
            "evidence_token_ids": reconstructed.get("token_ids") or [],
        }
        resolution_rule = str((direct_period or {}).get("resolution_rule") or "")
        item["parent_membership_required"] = bool(
            reconstructed
            and (
                reconstructed.get("semantic") == "DURATION"
                or "SCOPED_DURATION" in resolution_rule
                or "COMPOSITE" in resolution_rule
            )
        )
    # Producer-side C8 contract.  This runs after temporal hypotheses are
    # built but derives expected/observed group membership solely from source
    # header structure and geometry, never from the predicted periods.
    _attach_repeated_child_group_membership_contract(evidence, region_periods)
    if any(period is None for period in resolved_periods):
        failed = copy.deepcopy(e2)
        failed["status"] = "FAIL"
        unresolved = [
            str(row.get("resolution_status")) for row in hypotheses
            if row.get("candidate_period") is None and row.get("resolution_status")
        ]
        failed["failure_reason"] = _diagnostic_reason(
            unresolved[0] if unresolved else "HEADER_CONTEXT_INCOMPLETE"
        )
        failed["column_periods"] = []
        failed["canonical_period_keys"] = []
        failed["alignment_evidence"] = copy.deepcopy(original_evidence)
        for item in failed["alignment_evidence"]:
            item["period"] = None
            item["published_period"] = None
        failed["temporal_resolution_audit"] = {
            "status": "FAIL",
            "source_statement_section": source_section,
            "source_statement_trace": section_trace,
            "page_as_of_dates": source_context["page_as_of_dates"],
            "hypotheses": hypotheses,
            "scoped_header_paths": header_paths,
            "value_temporal_evidence_contexts": [
                row.get("temporal_evidence_context") for row in hypotheses
                if row.get("temporal_evidence_context")
            ],
            "row_semantic_trace": semantic_context,
            "failure_reason": failed["failure_reason"],
        }
        return failed
    published = copy.deepcopy(e2)
    published["alignment_evidence"] = evidence
    published["column_periods"] = resolved_periods
    published["canonical_period_keys"] = sorted({
        legacy.period_key(item.get("period"))
        for item in evidence if item.get("period") is not None
    })
    if all(item.get("period") is not None for item in evidence):
        published["status"] = "PASS"
        published["failure_reason"] = None
    published["temporal_resolution_audit"] = {
        "status": published.get("status"),
        "source_statement_section": source_section,
        "source_statement_trace": section_trace,
        "page_as_of_dates": source_context["page_as_of_dates"],
        "hypotheses": hypotheses,
        "scoped_header_paths": header_paths,
        "value_temporal_evidence_contexts": [
            row.get("temporal_evidence_context") for row in hypotheses
            if row.get("temporal_evidence_context")
        ],
        "row_semantic_trace": semantic_context,
        "failure_reason": published.get("failure_reason"),
    }
    return published


def _valid_canonical_period(period: dict | None) -> bool:
    """Validate the minimal typed-period contract without consulting Gold."""
    if not isinstance(period, dict):
        return False
    period_type = str(period.get("type") or "")
    try:
        if period_type == "POINT_IN_TIME":
            date.fromisoformat(str(period.get("date") or ""))
            return True
        if period_type == "RANGE":
            start = date.fromisoformat(str(period.get("start") or ""))
            end = date.fromisoformat(str(period.get("end") or ""))
            return start <= end
    except ValueError:
        return False
    return False


def apply_table_temporal_applicability_gate(e2: dict) -> dict:
    """Gate every E2 PASS, including mappings preserved from Semantic V2."""
    gated = copy.deepcopy(e2)
    evidence = gated.get("alignment_evidence") or []
    audit = gated.get("temporal_resolution_audit") or {}
    hypotheses = {
        int(row.get("value_index")): row
        for row in (audit.get("hypotheses") or [])
        if row.get("value_index") is not None
    }
    failures: list[dict] = []
    proof_rows: list[dict] = []
    for ordinal, item in enumerate(evidence):
        value_index = int(item.get("value_index", ordinal))
        proposed = copy.deepcopy(item.get("period"))
        item["proposed_period"] = proposed
        item["published_period"] = None
        hypothesis = hypotheses.get(value_index) or {}
        semantic = str(hypothesis.get("resolved_semantic") or "")
        relative_semantic = str(hypothesis.get("relative_semantic") or "")
        resolution_status = str(hypothesis.get("resolution_status") or "")
        context = hypothesis.get("temporal_evidence_context") or {}
        used_ids = list(context.get("used_evidence_ids") or [])
        resolution_rule = str((proposed or {}).get("resolution_rule") or "")
        period_type = str((proposed or {}).get("type") or "")
        type_supported = (
            (period_type == "POINT_IN_TIME" and semantic == "AS_OF")
            or (period_type == "RANGE" and semantic == "DURATION")
            or (
                resolution_status == "RESOLVED"
                and relative_semantic in {
                    "END_PERIOD", "BEGIN_PERIOD", "PRIOR_YEAR_END",
                    "CURRENT_PERIOD", "PREVIOUS_PERIOD",
                }
            )
            or resolution_rule.startswith(("R1_", "R2_", "R3_"))
        )
        if resolution_rule == "SEMANTIC_V2_EXPLICIT_QUARTER_HEADER":
            type_supported = period_type == "RANGE"
        reasons = []
        if not _valid_canonical_period(proposed):
            reasons.append("INVALID_CANONICAL_PERIOD")
        if not type_supported:
            reasons.append("TEMPORAL_ROLE_NOT_SOURCE_VERIFIED")
        if semantic in {"AS_OF", "DURATION"} and not used_ids:
            reasons.append("SOURCE_EVIDENCE_TRACE_EMPTY")
        proof_rows.append({
            "value_index": value_index,
            "period_type": period_type or None,
            "resolved_semantic": semantic or None,
            "relative_semantic": relative_semantic or None,
            "resolution_rule": resolution_rule or None,
            "used_evidence_ids": used_ids,
            "status": "VERIFIED" if not reasons else "REJECTED",
            "reasons": reasons,
        })
        if reasons:
            failures.append({"value_index": value_index, "reasons": reasons})
    lifecycle = {
        "stage": "PROPOSED_NOT_PUBLISHED",
        "applicability_status": "PASS" if not failures else "FAIL",
        "value_proofs": proof_rows,
        "failures": failures,
    }
    audit = copy.deepcopy(audit)
    audit["publication_lifecycle"] = lifecycle
    gated["temporal_resolution_audit"] = audit
    if gated.get("status") == "PASS" and (not evidence or failures):
        gated["status"] = "FAIL"
        gated["failure_reason"] = (
            "TEMPORAL_APPLICABILITY_UNVERIFIED" if failures
            else "TEMPORAL_HYPOTHESIS_INCOMPLETE"
        )
        gated["column_periods"] = []
        gated["canonical_period_keys"] = []
    return gated


def finalize_temporal_publication(e2: dict, decision: dict) -> dict:
    """Atomically publish proposals only after applicability and C8/C7."""
    finalized = copy.deepcopy(e2)
    publish = (
        finalized.get("status") == "PASS"
        and decision.get("decision") in {"KEEP_VERIFIED", "RECONCILE"}
    )
    for item in finalized.get("alignment_evidence") or []:
        proposed = copy.deepcopy(item.get("proposed_period", item.get("period")))
        item["proposed_period"] = proposed
        item["published_period"] = proposed if publish else None
    audit = finalized.get("temporal_resolution_audit")
    if isinstance(audit, dict):
        lifecycle = audit.setdefault("publication_lifecycle", {})
        lifecycle["stage"] = "PUBLISHED" if publish else "NOT_PUBLISHED"
        lifecycle["final_decision"] = decision.get("decision")
        lifecycle["final_reason"] = decision.get("reason")
    return finalized


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument(
        "--e2-change-level", choices=sorted(E2_LEVELS), default="BASELINE",
        help="Run the frozen baseline or cumulative E2 changes A, AB, ABC.",
    )
    parser.add_argument(
        "--semantic-publication-gate", action="store_true",
        help="Apply common applicability verification and delayed publication.",
    )
    parser.add_argument(
        "--c8-contract", choices=("verified_membership", "pre_verified_membership"),
        default="verified_membership",
    )
    args = parser.parse_args()

    legacy = load_legacy()
    legacy.self_check_constraints()
    if args.c8_contract == "pre_verified_membership":
        from run_deferred_35pdf_sgstr import c8_pre_verified_membership_contract

        legacy.c8_parent_group_coverage = lambda e2: c8_pre_verified_membership_contract(legacy, e2)
    registry_rows = read_jsonl(BENCH / "source" / "benchmark_records.jsonl")
    original_chunks_all = {
        row["chunk_id"]: row
        for row in read_jsonl(BENCH / "chunking" / "chunks_clean.jsonl")
    }
    registry_by_chunk = {row["chunk_id"]: row for row in registry_rows}
    missing = set(registry_by_chunk) - set(original_chunks_all)
    if missing:
        raise RuntimeError(f"Unified registry chunks are missing: {sorted(missing)[:10]}")
    candidates = {
        chunk_id: adapt_chunk(original_chunks_all[chunk_id])
        for chunk_id in registry_by_chunk
    }
    population = {
        chunk_id: str(registry.get("benchmark_stratum") or "UNSPECIFIED")
        for chunk_id, registry in registry_by_chunk.items()
    }

    split_rows = read_jsonl(BENCH / "source" / "pdf_split_manifest.jsonl")
    pdf_index = {
        Path(row["relative_path"]).stem: (row["dataset_split"], ROOT / row["relative_path"])
        for row in split_rows
    }
    document_temporal_contexts: dict[str, dict] = {}
    for document_id in sorted({candidate["document_id"] for candidate in candidates.values()}):
        split, pdf_path = pdf_index[document_id]
        sample = next(
            candidate for candidate in candidates.values()
            if candidate["document_id"] == document_id
        )
        detail = (sample.get("document_metadata") or {}).get("reporting_period_detail")
        document_temporal_contexts[document_id] = load_document_temporal_context(
            pdf_path, split, document_id, detail,
        )
    grouped: dict[tuple[str, int], list[str]] = defaultdict(list)
    for chunk_id, candidate in candidates.items():
        grouped[(candidate["document_id"], int(candidate["source_location"]["page"]))].append(chunk_id)

    config = PipelineConfig(table_allow_single_row=True)
    decisions: list[dict] = []
    evidence_rows: list[dict] = []
    page_rows: list[dict] = []
    started = time.perf_counter()
    for page_index, ((document_id, page_number), chunk_ids) in enumerate(sorted(grouped.items()), 1):
        split, pdf_path = pdf_index[document_id]
        registered_geometry = None
        for chunk_id in chunk_ids:
            registry = registry_by_chunk.get(chunk_id)
            if registry and registry.get("page_geometry_path"):
                registered_geometry = ROOT / registry["page_geometry_path"]
                break
        geometry, geometry_source = load_page_geometry(
            document_id, page_number, split, pdf_path, registered_geometry,
        )
        words = [OCRWord.from_dict(row) for row in geometry.get("words") or []]
        metadata = candidates[chunk_ids[0]].get("document_metadata") or {}
        temporal_context = document_temporal_contexts[document_id]
        layout = detect_financial_table(
            str(geometry.get("text") or ""),
            words,
            int(geometry["width"]),
            page=page_number,
            page_height=int(geometry["height"]),
            inherited_statement_type=(candidates[chunk_ids[0]].get("context") or {}).get("statement_type"),
            reporting_period_detail=temporal_context,
            config=config,
        )
        lines = group_words_into_lines(words, config.line_y_tolerance_ratio)
        for chunk_id in chunk_ids:
            candidate = candidates[chunk_id]
            e1 = legacy.locate_source_row(candidate, lines, layout)
            e2 = legacy.align_header_value_period(candidate, lines, int(geometry["width"]), e1)
            enrichment_args = (
                e1.get("table_region"),
                legacy,
                temporal_context,
                (candidate.get("context") or {}).get("statement_type"),
                str(geometry.get("text") or ""),
            )
            enrichment_kwargs = {
                "page_lines": lines,
                "source_row": e1.get("selected"),
                "page_number": page_number,
            }
            if E2_CONFIGS[args.e2_change_level].resolver == "SELECTIVE":
                # V3 is a selective recovery layer, not a replacement for a
                # V2 mapping that has already passed all semantic and scope
                # checks. This prevents newly discovered parent candidates
                # from changing or invalidating an existing verified path.
                v2_e2 = enrich_relative_parent_evidence(
                    copy.deepcopy(e2), *enrichment_args,
                    change_level="SEMANTIC_V2", **enrichment_kwargs,
                )
                v2_failure_reason = str(v2_e2.get("failure_reason") or "")
                v3_eligible_failures = {
                    "RELATIVE_PERIOD_RELATION_UNDEFINED",
                    "TEMPORAL_SEMANTICS_UNRESOLVED",
                    "HEADER_CONTEXT_INCOMPLETE",
                }
                v3_attempted = (
                    v2_e2.get("status") != "PASS"
                    and v2_failure_reason in v3_eligible_failures
                )
                e2 = (
                    enrich_relative_parent_evidence(
                        copy.deepcopy(e2), *enrichment_args,
                        change_level="SEMANTIC_V3", **enrichment_kwargs,
                    )
                    if v3_attempted else v2_e2
                )
                if isinstance(e2.get("temporal_resolution_audit"), dict):
                    if v2_e2.get("status") == "PASS":
                        activation = "V2_PASS_PRESERVED"
                    elif v3_attempted:
                        activation = "V2_FAIL_TARGETED_RECOVERY_ATTEMPTED"
                    else:
                        activation = "V2_FAIL_SAFETY_PRESERVED"
                    e2["temporal_resolution_audit"]["v3_activation"] = activation
                    e2["temporal_resolution_audit"]["v2_failure_reason"] = (
                        None if v2_e2.get("status") == "PASS"
                        else v2_failure_reason
                    )
            else:
                e2 = enrich_relative_parent_evidence(
                    e2, *enrichment_args,
                    change_level=args.e2_change_level, **enrichment_kwargs,
                )
            if args.semantic_publication_gate:
                e2 = apply_table_temporal_applicability_gate(e2)
            e2_failure_group, e2_mapping_status = classify_failure_reason(
                e2.get("failure_reason")
            )
            e2["failure_group"] = e2_failure_group
            e2["failure_group_mapping_status"] = e2_mapping_status
            if isinstance(e2.get("temporal_resolution_audit"), dict):
                e2["temporal_resolution_audit"]["failure_group"] = e2_failure_group
                e2["temporal_resolution_audit"][
                    "failure_group_mapping_status"
                ] = e2_mapping_status
            decision = legacy.make_final_decision(candidate, e1, e2)
            if args.semantic_publication_gate:
                e2 = finalize_temporal_publication(e2, decision)
            decision_failure_reason = (
                decision.get("reason") if decision.get("decision") == "ABSTAIN" else None
            )
            decision_failure_group, decision_mapping_status = classify_failure_reason(
                decision_failure_reason
            )
            decision.update({
                "record_id": registry_by_chunk.get(chunk_id, {}).get("record_id"),
                "population": population[chunk_id],
                "schema_version": f"sgstr_e2_scoped_temporal_resolver_{args.e2_change_level.casefold()}",
                "failure_reason": decision_failure_reason,
                "failure_group": decision_failure_group,
                "failure_group_mapping_status": decision_mapping_status,
            })
            decisions.append(decision)
            evidence_rows.append({
                "record_id": decision.get("record_id"),
                "chunk_id": chunk_id,
                "population": population[chunk_id],
                "geometry_source": geometry_source,
                "e1": e1,
                "e2": e2,
            })
        page_rows.append({
            "document_id": document_id,
            "page": page_number,
            "geometry_source": geometry_source,
            "candidate_count": len(chunk_ids),
            "valid_region_count": sum(region.is_valid for region in layout.regions),
            "relative_region_count": sum(
                any(header.relative_semantic for header in region.header_candidates)
                for region in layout.regions
            ),
            "opening_balance_source": temporal_context.get("opening_balance_source"),
            "opening_balance_status": temporal_context.get("opening_balance_status"),
        })
        print(f"SGSTR_RELATIVE_PAGE {page_index}/{len(grouped)} {document_id} p{page_number}", flush=True)

    decisions.sort(key=lambda row: (row["population"], row["chunk_id"]))
    evidence_rows.sort(key=lambda row: (row["population"], row["chunk_id"]))
    args.output_dir.mkdir(parents=True, exist_ok=True)
    decisions_path = args.output_dir / "decisions.jsonl"
    evidence_path = args.output_dir / "source_evidence.jsonl"
    pages_path = args.output_dir / "page_processing.jsonl"
    write_jsonl(decisions_path, decisions)
    write_jsonl(evidence_path, evidence_rows)
    write_jsonl(pages_path, page_rows)
    failure_summary = summarize_failures(
        (str(row["record_id"]), row.get("failure_reason"))
        for row in decisions if row.get("decision") == "ABSTAIN"
    )
    manifest = {
        "status": "INFERENCE_COMPLETE_BEFORE_GOLD_ACCESS",
        "implementation": f"RQ1C_E1_E2_SCOPED_TEMPORAL_RESOLVER_C8_C7_{args.e2_change_level}",
        "e2_change_level": args.e2_change_level,
        "c8_contract": args.c8_contract,
        "records": len(decisions),
        "pages": len(grouped),
        "population_counts": dict(Counter(population.values())),
        "decision_counts": dict(Counter(row["decision"] for row in decisions)),
        "failure_taxonomy": failure_summary,
        "decision_counts_by_population": {
            group: dict(Counter(row["decision"] for row in decisions if row["population"] == group))
            for group in sorted(set(population.values()))
        },
        "runtime_seconds": time.perf_counter() - started,
        "schema_policy": "UNCHANGED_RQ1C_TABLE_ROW_FIELDS",
        "value_index_used": False,
        "query_accessed": False,
        "gold_accessed": False,
        "runner_sha256": sha256(Path(__file__)),
        "legacy_runner_sha256": sha256(LEGACY),
        "decisions_sha256": sha256(decisions_path),
        "source_evidence_sha256": sha256(evidence_path),
        "page_processing_sha256": sha256(pages_path),
    }
    (args.output_dir / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8",
    )
    print(json.dumps(manifest, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
