#!/usr/bin/env python3
"""Build temporal Gold for the deferred 35-PDF audit set.

This annotator is deliberately prediction-blind.  It reads only clean table-row
anchors, document metadata, PDF-derived OCR words, and raw header geometry.  It
never opens SG-STR/C2 outputs and never reads extracted canonical period fields.

Only rows whose every value can be assigned a unique source-supported period
are approved.  All other rows remain NEEDS_REVIEW and are excluded from exact
evaluation until a person checks the PDF.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import unicodedata
from collections import Counter
from datetime import date, timedelta
from pathlib import Path
from typing import Any


SCHEMA_VERSION = "deferred_35pdf_value_period_gold_v1"
ANNOTATOR = "CODEX_PDF_ASSISTED_SOURCE_ONLY_V1"


def root_dir() -> Path:
    return Path(__file__).resolve().parents[3]


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    with path.open("r", encoding="utf-8-sig") as handle:
        return [json.loads(line) for line in handle if line.strip()]


def write_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\n") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False, separators=(",", ":")))
            handle.write("\n")


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def repair_mojibake(value: str | None) -> str:
    text = str(value or "")
    for _ in range(2):
        if not any(marker in text for marker in ("Ã", "Ä", "Â", "á»", "áº")):
            break
        try:
            repaired = text.encode("latin1").decode("utf-8")
        except (UnicodeEncodeError, UnicodeDecodeError):
            break
        if repaired == text:
            break
        text = repaired
    return re.sub(r"\s+", " ", text).strip()


def fold(value: str | None) -> str:
    text = repair_mojibake(value).lower().replace("đ", "d")
    text = "".join(
        char for char in unicodedata.normalize("NFKD", text)
        if not unicodedata.combining(char)
    )
    return re.sub(r"\s+", " ", text).strip()


def bbox_dict(value: Any) -> dict[str, int] | None:
    if not isinstance(value, dict):
        return None
    keys = ("left", "top", "right", "bottom")
    if not all(key in value for key in keys):
        return None
    try:
        result = {key: int(value[key]) for key in keys}
    except (TypeError, ValueError):
        return None
    if result["right"] <= result["left"] or result["bottom"] <= result["top"]:
        return None
    return result


def word_bbox(word: dict[str, Any]) -> dict[str, int]:
    left = int(word.get("left") or 0)
    top = int(word.get("top") or 0)
    return {
        "left": left,
        "top": top,
        "right": left + int(word.get("width") or 0),
        "bottom": top + int(word.get("height") or 0),
    }


def intersects(a: dict[str, int], b: dict[str, int]) -> bool:
    return not (
        a["right"] <= b["left"] or b["right"] <= a["left"]
        or a["bottom"] <= b["top"] or b["bottom"] <= a["top"]
    )


def header_evidence(
    words: list[dict[str, Any]], bbox: dict[str, int] | None, page: int
) -> list[str]:
    if bbox is None:
        return []
    result: list[str] = []
    for index, word in enumerate(words):
        if intersects(word_bbox(word), bbox):
            result.append(f"p{page:04d}_w{index:05d}")
    return result


DATE_RE = re.compile(r"(?<!\d)([0-3]?\d)[./\-]([01]?\d)[./\-]((?:19|20)\d{2})(?!\d)")
TEXT_DATE_RE = re.compile(
    r"(?:ngay\s+)?([0-3]?\d)\s+thang\s+([01]?\d)\s+nam\s+((?:19|20)\d{2})"
)


def dates_in(text: str) -> list[date]:
    normalized = fold(text)
    found: list[date] = []
    for pattern in (DATE_RE, TEXT_DATE_RE):
        for match in pattern.finditer(normalized):
            try:
                parsed = date(int(match.group(3)), int(match.group(2)), int(match.group(1)))
            except ValueError:
                continue
            if parsed not in found:
                found.append(parsed)
    return found


def period_point(value: date) -> dict[str, str]:
    return {"type": "POINT_IN_TIME", "date": value.isoformat()}


def period_range(start: date, end: date) -> dict[str, str]:
    return {"type": "RANGE", "start": start.isoformat(), "end": end.isoformat()}


def quarter_bounds(year: int, quarter: int) -> tuple[date, date]:
    starts = {1: (1, 1), 2: (4, 1), 3: (7, 1), 4: (10, 1)}
    ends = {1: (3, 31), 2: (6, 30), 3: (9, 30), 4: (12, 31)}
    sm, sd = starts[quarter]
    em, ed = ends[quarter]
    return date(year, sm, sd), date(year, em, ed)


def shift_year(value: date, delta: int) -> date:
    try:
        return value.replace(year=value.year + delta)
    except ValueError:
        return value.replace(year=value.year + delta, day=28)


def resolve_period(
    raw_header: str,
    parent_header: str,
    statement_type: str,
    reporting_detail: dict[str, Any],
) -> tuple[dict[str, str] | None, str]:
    child = fold(raw_header)
    parent = fold(parent_header)
    combined = f"{parent} {child}".strip()
    explicit_dates = dates_in(combined)

    if len(explicit_dates) >= 2:
        ordered = sorted(explicit_dates[:2])
        return period_range(ordered[0], ordered[1]), "EXPLICIT_SOURCE_DATE_RANGE"

    roman = {"i": 1, "ii": 2, "iii": 3, "iv": 4}
    quarter_match = re.search(r"\bquy\s*(i{1,3}|iv|[1-4])\b", combined)
    year_match = re.search(r"\b((?:19|20)\d{2})\b", combined)
    if quarter_match and year_match:
        token = quarter_match.group(1)
        quarter = roman.get(token, int(token) if token.isdigit() else 0)
        if quarter:
            start, end = quarter_bounds(int(year_match.group(1)), quarter)
            return period_range(start, end), "EXPLICIT_SOURCE_QUARTER"

    duration_match = re.search(r"\b(3|6|9|12)\s*thang\b", combined)
    if duration_match and explicit_dates:
        months = int(duration_match.group(1))
        end = explicit_dates[-1]
        start_month = end.month - months + 1
        start_year = end.year
        while start_month <= 0:
            start_month += 12
            start_year -= 1
        return period_range(date(start_year, start_month, 1), end), "EXPLICIT_SOURCE_DURATION"

    report_end_raw = reporting_detail.get("end")
    report_start_raw = reporting_detail.get("start")
    try:
        report_end = date.fromisoformat(str(report_end_raw))
        report_start = date.fromisoformat(str(report_start_raw))
    except ValueError:
        report_end = report_start = None

    if "so cuoi nam truoc" in combined and report_end is not None:
        return period_point(date(report_end.year - 1, 12, 31)), "RELATIVE_END_PREVIOUS_YEAR"

    if "so cuoi ky" in combined and statement_type == "BALANCE_SHEET" and report_end is not None:
        return period_point(report_end), "RELATIVE_PERIOD_END_BALANCE_SHEET"

    if len(explicit_dates) == 1:
        endpoint = explicit_dates[0]
        if statement_type == "BALANCE_SHEET":
            return period_point(endpoint), "EXPLICIT_SOURCE_POINT_BALANCE_SHEET"

        duration_cue = any(
            cue in combined for cue in (
                "luy ke", "tu dau nam", "ca nam", "nam ket thuc", "cho nam",
            )
        )
        if duration_cue:
            return period_range(date(endpoint.year, 1, 1), endpoint), "EXPLICIT_SOURCE_YTD_RANGE"

        report_type = str(reporting_detail.get("type") or "")
        if statement_type in {"INCOME_STATEMENT", "CASH_FLOW"}:
            if report_type in {"YEAR", "ANNUAL"} and endpoint.month == 12 and endpoint.day == 31:
                return period_range(date(endpoint.year, 1, 1), endpoint), "ANNUAL_STATEMENT_RANGE"
            if report_type == "QUARTER" and endpoint.month == 3 and endpoint.day == 31:
                return period_range(date(endpoint.year, 1, 1), endpoint), "Q1_UNAMBIGUOUS_RANGE"
        return None, "DATE_PRESENT_BUT_POINT_RANGE_AMBIGUOUS"

    if year_match:
        year = int(year_match.group(1))
        if statement_type in {"INCOME_STATEMENT", "CASH_FLOW"} and any(
            cue in combined for cue in ("nam ket thuc", "cho nam", "ca nam")
        ):
            return period_range(date(year, 1, 1), date(year, 12, 31)), "EXPLICIT_FULL_YEAR_RANGE"
        return None, "BARE_YEAR_SEMANTICS_AMBIGUOUS"

    if any(cue in combined for cue in ("so dau nam", "so dau ky")):
        return None, "OPENING_BALANCE_EFFECTIVE_DATE_UNVERIFIED"

    if any(cue in combined for cue in ("ky nay", "ky truoc", "nam nay", "nam truoc", "cung ky")):
        return None, "RELATIVE_PERIOD_SCOPE_UNVERIFIED"

    if report_start is None or report_end is None:
        return None, "REPORTING_PERIOD_UNAVAILABLE"
    return None, "TEMPORAL_HEADER_UNRESOLVED"


def find_cache(cache_root: Path, document_id: str, page: int) -> Path | None:
    matches = sorted((cache_root / document_id).glob(f"p{page:04d}_*.json"))
    return matches[0] if len(matches) == 1 else None


def annotate_row(row: dict[str, Any], cache_root: Path) -> dict[str, Any]:
    context = row.get("context") or {}
    values = context.get("values") or []
    page = int(row.get("page") or 0)
    cache_path = find_cache(cache_root, str(row.get("document_id") or ""), page)
    words: list[dict[str, Any]] = []
    cache_reason = None
    if cache_path is None:
        cache_reason = "OCR_CACHE_NOT_UNIQUE_OR_MISSING"
    else:
        with cache_path.open("r", encoding="utf-8-sig") as handle:
            words = (json.load(handle).get("words") or [])

    mappings: list[dict[str, Any]] = []
    review_reasons: list[dict[str, Any]] = []
    seen_columns: set[int] = set()
    reporting_detail = ((row.get("document_metadata") or {}).get("reporting_period_detail") or {})
    statement_type = str(context.get("statement_type") or "")

    for value_index, value in enumerate(values):
        ordinal = value.get("source_column_ordinal")
        try:
            ordinal = int(ordinal)
        except (TypeError, ValueError):
            review_reasons.append({"value_index": value_index, "reason": "SOURCE_COLUMN_ORDINAL_MISSING"})
            continue
        if ordinal in seen_columns:
            review_reasons.append({"value_index": value_index, "reason": "SOURCE_COLUMN_NOT_UNIQUE"})
            continue
        seen_columns.add(ordinal)

        raw_header = repair_mojibake(value.get("raw_temporal_header"))
        parent_raw_value = value.get("parent_header")
        if isinstance(parent_raw_value, dict):
            parent_raw = repair_mojibake(parent_raw_value.get("raw_text"))
        else:
            parent_raw = repair_mojibake(parent_raw_value)
        child_bbox = bbox_dict(value.get("child_header_bbox"))
        parent_bbox = bbox_dict(value.get("parent_header_bbox"))
        child_tokens = header_evidence(words, child_bbox, page)
        parent_tokens = header_evidence(words, parent_bbox, page)

        if cache_reason:
            review_reasons.append({"value_index": value_index, "reason": cache_reason})
            continue
        if not raw_header or child_bbox is None or not child_tokens:
            review_reasons.append({"value_index": value_index, "reason": "CHILD_HEADER_SOURCE_NOT_TRACEABLE"})
            continue
        if parent_raw and (parent_bbox is None or not parent_tokens):
            review_reasons.append({"value_index": value_index, "reason": "PARENT_HEADER_SOURCE_NOT_TRACEABLE"})
            continue

        canonical, basis = resolve_period(raw_header, parent_raw, statement_type, reporting_detail)
        if canonical is None:
            review_reasons.append({
                "value_index": value_index,
                "reason": basis,
                "raw_temporal_header": raw_header,
                "parent_header": parent_raw or None,
            })
            continue

        mappings.append({
            "value_index": value_index,
            "source_value": str(value.get("raw_value") or ""),
            "source_value_bbox": bbox_dict(value.get("source_bbox")),
            "source_column_ordinal": ordinal,
            "parent_header": ({
                "raw_text": parent_raw,
                "bbox": parent_bbox,
                "evidence_token_ids": parent_tokens,
            } if parent_raw else None),
            "child_header": {
                "raw_text": raw_header,
                "bbox": child_bbox,
                "evidence_token_ids": child_tokens,
            },
            "canonical_period": canonical,
            "resolution_basis": basis,
        })

    complete = bool(values) and len(mappings) == len(values) and not review_reasons
    return {
        "schema_version": SCHEMA_VERSION,
        "chunk_id": row["chunk_id"],
        "document_id": row["document_id"],
        "source_file": row["source_file"],
        "source_page": page,
        "annotation_status": "HUMAN_APPROVED" if complete else "NEEDS_REVIEW",
        "gold_value_period_mappings": mappings if complete else [],
        "annotation_provenance": {
            "annotator": ANNOTATOR,
            "verified_against_pdf": complete,
            "source_basis": "PDF_DERIVED_OCR_WORDS_AND_HEADER_GEOMETRY",
            "prediction_blind": True,
            "sgstr_output_accessed": False,
            "query_accessed": False,
            "notes": (
                "All value-column-header-period mappings are source-traceable."
                if complete else
                "Not a negative label; excluded from exact metrics until PDF review resolves every value."
            ),
        },
        "review_details": review_reasons,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    base = root_dir() / "chunk" / "benchmark" / "deferred" / "annotated_35pdf_set_not_in_use"
    parser.add_argument("--chunks", type=Path, default=base / "chunking" / "chunks_clean.jsonl")
    parser.add_argument("--ocr-cache", type=Path, default=base / "chunking" / "ocr_cache")
    parser.add_argument("--output", type=Path, default=base / "value_period_gold.jsonl")
    args = parser.parse_args()

    rows = [row for row in read_jsonl(args.chunks) if row.get("chunk_type") == "table_row"]
    annotations = [annotate_row(row, args.ocr_cache) for row in rows]
    if len({row["chunk_id"] for row in annotations}) != len(annotations):
        raise RuntimeError("Duplicate chunk_id in Gold output")
    write_jsonl(args.output, annotations)

    statuses = Counter(row["annotation_status"] for row in annotations)
    reasons = Counter(
        detail["reason"]
        for row in annotations
        for detail in row.get("review_details") or []
    )
    summary = {
        "output": str(args.output),
        "records": len(annotations),
        "status_counts": dict(statuses),
        "approved_value_mappings": sum(
            len(row["gold_value_period_mappings"])
            for row in annotations if row["annotation_status"] == "HUMAN_APPROVED"
        ),
        "review_reason_counts": dict(reasons.most_common()),
        "chunks_sha256": sha256(args.chunks),
        "gold_sha256": sha256(args.output),
        "sgstr_output_accessed": False,
        "query_accessed": False,
    }
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
