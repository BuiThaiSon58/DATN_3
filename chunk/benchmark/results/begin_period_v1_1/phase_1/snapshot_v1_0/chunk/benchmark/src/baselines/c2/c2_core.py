#!/usr/bin/env python3
"""Core prompt, validation, voting, and output logic for Qwen3-4B C2."""

from __future__ import annotations

import hashlib
import json
import re
import unicodedata
from collections import Counter, defaultdict
from copy import deepcopy
from datetime import date
from pathlib import Path
from typing import Any, Iterable

from jsonschema import Draft202012Validator, FormatChecker


STAGE1_LABELS = (
    "BALANCE_SHEET",
    "INCOME_STATEMENT",
    "CASH_FLOW_STATEMENT",
    "NOTES",
    "OTHER",
    "UNKNOWN",
)

ABSTAIN_REASONS = (
    "MISSING_TEMPORAL_HEADER",
    "AMBIGUOUS_COLUMN_ORDER",
    "AMBIGUOUS_PARENT_HEADER_SCOPE",
    "CONFLICTING_TEMPORAL_EVIDENCE",
    "INCOMPLETE_SOURCE_CONTEXT",
    "UNSUPPORTED_TEMPORAL_EXPRESSION",
    "OTHER",
)

CONTROL_ONLY_KEYS = {
    "record_id",
    "chunk_id",
    "benchmark_status",
    "comparison_population",
    "schema_version",
    "task",
    "stage1_result_ref",
}

FORBIDDEN_MODEL_KEYS = {
    "chunk_id",
    "source_file",
    "pdf_path",
    "pdf_sha256",
    "query",
    "query_id",
    "query_period",
    "evidence_periods",
    "column_headers",
    "period_label",
    "header_groups",
    "composite_headers",
    "candidate_text",
    "gold_provenance",
    "gold_value_period_mappings",
    "extracted_provenance",
    "initial_period",
    "initial_value_period_mappings",
    "sgstr_output",
}


STAGE1_RESPONSE_SCHEMA: dict[str, Any] = {
    "type": "object",
    "additionalProperties": False,
    "required": ["status", "statement_type", "evidence_token_ids", "reason_code"],
    "properties": {
        "status": {"enum": ["DETERMINED", "ABSTAIN"]},
        "statement_type": {"enum": list(STAGE1_LABELS)},
        "evidence_token_ids": {
            "type": "array",
            "items": {"type": "string", "pattern": r"^L[0-9]{3,}_T[0-9]{3,}$"},
            "uniqueItems": True,
            "maxItems": 12,
        },
        "reason_code": {"type": ["string", "null"]},
    },
}


PERIOD_RESPONSE_SCHEMA: dict[str, Any] = {
    "oneOf": [
        {"type": "null"},
        {
            "type": "object",
            "additionalProperties": False,
            "required": ["type", "date"],
            "properties": {
                "type": {"const": "POINT_IN_TIME"},
                "date": {"type": "string", "format": "date"},
            },
        },
        {
            "type": "object",
            "additionalProperties": False,
            "required": ["type", "start", "end"],
            "properties": {
                "type": {"const": "RANGE"},
                "start": {"type": "string", "format": "date"},
                "end": {"type": "string", "format": "date"},
            },
        },
    ]
}


STAGE2_RESPONSE_SCHEMA: dict[str, Any] = {
    "type": "object",
    "additionalProperties": False,
    "required": [
        "target_value_index",
        "status",
        "source_column_ordinal",
        "parent_header_token_ids",
        "child_header_token_ids",
        "canonical_period",
        "evidence_token_ids",
        "reason_code",
    ],
    "properties": {
        "target_value_index": {"type": "integer", "minimum": 0},
        "status": {"enum": ["MAPPED", "ABSTAIN"]},
        "source_column_ordinal": {"type": ["integer", "null"], "minimum": 0},
        "parent_header_token_ids": {
            "type": ["array", "null"],
            "items": {"type": "string", "pattern": r"^L[0-9]{3,}_T[0-9]{3,}$"},
            "uniqueItems": True,
        },
        "child_header_token_ids": {
            "type": ["array", "null"],
            "items": {"type": "string", "pattern": r"^L[0-9]{3,}_T[0-9]{3,}$"},
            "uniqueItems": True,
        },
        "canonical_period": PERIOD_RESPONSE_SCHEMA,
        "evidence_token_ids": {
            "type": "array",
            "items": {"type": "string", "pattern": r"^L[0-9]{3,}_T[0-9]{3,}$"},
            "uniqueItems": True,
        },
        "reason_code": {"type": ["string", "null"]},
    },
}


def read_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    with path.open("r", encoding="utf-8-sig") as handle:
        for line_number, line in enumerate(handle, 1):
            if not line.strip():
                continue
            try:
                value = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(f"{path}:{line_number}: invalid JSON: {exc}") from exc
            if not isinstance(value, dict):
                raise ValueError(f"{path}:{line_number}: expected JSON object")
            records.append(value)
    return records


def write_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(value, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


def write_jsonl(path: Path, records: Iterable[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\n") as handle:
        for record in records:
            handle.write(json.dumps(record, ensure_ascii=False, separators=(",", ":")))
            handle.write("\n")


def append_jsonl(path: Path, record: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8", newline="\n") as handle:
        handle.write(json.dumps(record, ensure_ascii=False, separators=(",", ":")))
        handle.write("\n")


def canonical_json(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def sha256_text(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _walk(value: Any, path: tuple[Any, ...] = ()) -> Iterable[tuple[str, tuple[Any, ...], Any]]:
    if isinstance(value, dict):
        for key, nested in value.items():
            yield "key", path + (key,), key
            yield from _walk(nested, path + (key,))
    elif isinstance(value, list):
        for index, nested in enumerate(value):
            yield from _walk(nested, path + (index,))
    elif isinstance(value, str):
        yield "string", path, value


def assert_model_payload_safe(payload: dict[str, Any]) -> None:
    for kind, path, value in _walk(payload):
        location = ".".join(str(part) for part in path)
        if kind == "key" and value in (CONTROL_ONLY_KEYS | FORBIDDEN_MODEL_KEYS):
            raise PermissionError(f"forbidden model payload key at {location}: {value}")
        if kind == "string":
            lowered = value.lower()
            if lowered.endswith(".pdf"):
                raise PermissionError(f"PDF identity leaked at {location}")
            if re.search(r"(?:^|[/\\])(?:data|chunk)[/\\]", value, re.I):
                raise PermissionError(f"source path leaked at {location}")


def build_stage1_payload(record: dict[str, Any]) -> dict[str, Any]:
    row_top = record["candidate_anchor"]["row_bbox"]["top"]
    source_evidence = {
        **record["source_evidence"],
        "rendering_policy": "OCR_LINES_STRICTLY_ABOVE_TARGET_ROW_TOP_TO_BOTTOM",
        "ocr_lines": sorted(
            (
                line
                for line in record["source_evidence"]["ocr_lines"]
                if line["bbox"]["bottom"] < row_top
            ),
            key=lambda item: (item["bbox"]["top"], item["bbox"]["left"]),
        ),
    }
    payload = {
        "candidate_anchor": record["candidate_anchor"],
        "source_evidence": source_evidence,
    }
    assert_model_payload_safe(payload)
    return payload


def _is_temporal_header_candidate(line: dict[str, Any]) -> bool:
    """Select raw header candidates without deriving or normalizing a period."""
    folded = _fold_text(str(line.get("text", "")))
    if _dates_in_text(str(line.get("text", ""))):
        return True
    if re.search(r"\b20\d{2}\b", folded):
        return True
    return bool(
        re.search(
            r"\b(?:quy|quarter|ky\s+nay|ky\s+truoc|cung\s+ky\s+nam\s+truoc|nam\s+nay|nam\s+truoc|luy\s*ke|dau\s*nam|so\s+dau\s+nam|so\s+dau\s+ky|so\s+cuoi\s+ky|so\s+cuoi\s+nam\s+truoc|ket\s*thuc|tai\s+ngay|giai\s+doan)\b"
            r"|\b(?:3|6|9|12|ba|sau|chin|muoi\s+hai)\s*thang\b",
            folded,
        )
    )


def _temporal_token_ids(line: dict[str, Any]) -> set[str]:
    """Return only source tokens that themselves participate in a time expression.

    The line-level detector deliberately has high recall. This second filter
    prevents a temporal phrase in a row label (for example ``lũy kế`` or
    ``năm nay``) from turning the numeric values on that row into header tokens.
    """
    words = line["raw_words"]
    folded_words = [_fold_text(word["text"]) for word in words]
    selected: set[str] = set()
    temporal_cues = {
        "quy", "q", "ky", "tai", "ngay", "tu", "den", "ket", "thuc",
        "giai", "doan", "luy", "ke", "dau", "cuoi", "so", "cung",
        "nay", "truoc", "nam", "thang", "quarter",
    }
    for index, (word, folded) in enumerate(zip(words, folded_words)):
        direct = bool(_dates_in_text(word["text"])) or bool(
            re.fullmatch(r"(?:20\d{2}|q[1-4]|[1-4]/20\d{2}|[ivx]{1,3}/20\d{2})", folded)
        )
        if direct or folded in temporal_cues:
            selected.add(word["token_id"])
            continue
        previous = folded_words[index - 1] if index else ""
        following = folded_words[index + 1] if index + 1 < len(words) else ""
        if re.fullmatch(r"(?:[1-4]|[ivx]{1,3})", folded) and previous in {"quy", "q", "quarter"}:
            selected.add(word["token_id"])
        elif re.fullmatch(r"(?:3|6|9|12|ba|sau|chin)", folded) and following == "thang":
            selected.add(word["token_id"])
    return selected


def build_stage2_payload(record: dict[str, Any]) -> dict[str, Any]:
    ordinal_by_value, windows = _column_layout(record)
    target_index = record["target_value_index"]
    target_ordinal = ordinal_by_value[target_index]
    target_value = next(
        value
        for value in record["candidate_anchor"]["ordered_values"]
        if value["value_index"] == target_index
    )
    row_top = record["candidate_anchor"]["row_bbox"]["top"]
    header_candidates = []
    source_lines = sorted(
        record["source_evidence"]["ocr_lines"],
        key=lambda item: (item["bbox"]["top"], item["bbox"]["left"]),
    )
    for line in source_lines:
        if line["bbox"]["bottom"] >= row_top:
            continue
        if not _is_temporal_header_candidate(line):
            continue
        temporal_ids = _temporal_token_ids(line)
        words = []
        for word in line["raw_words"]:
            center_x = _center_x(word["bbox"])
            overlaps = [
                ordinal
                for ordinal, (left, right) in enumerate(windows)
                if left <= center_x <= right
            ]
            words.append({
                "token_id": word["token_id"],
                "text": word["text"],
                "bbox": word["bbox"],
                "candidate_numeric_column_ordinals": overlaps,
                "is_temporal_token": word["token_id"] in temporal_ids,
            })
        header_candidates.append({
            "evidence_id": line["evidence_id"],
            "text": line["text"],
            "bbox": line["bbox"],
            "raw_words": words,
        })
    target_child_lines = [
        {
            "evidence_id": line["evidence_id"],
            "bbox": line["bbox"],
            "token_ids": [
                word["token_id"]
                for word in line["raw_words"]
                if target_ordinal in word["candidate_numeric_column_ordinals"]
                and word["is_temporal_token"]
            ],
        }
        for line in header_candidates
    ]
    target_child_lines = [item for item in target_child_lines if item["token_ids"]]
    ranked_child_lines = sorted(
        target_child_lines,
        key=lambda item: (item["bbox"]["bottom"], item["bbox"]["left"]),
        reverse=True,
    )
    nearest_child_lines = ranked_child_lines[:1]
    if len(ranked_child_lines) > 1:
        nearest = ranked_child_lines[0]
        preceding = ranked_child_lines[1]
        nearest_height = max(1, nearest["bbox"]["bottom"] - nearest["bbox"]["top"])
        preceding_height = max(
            1, preceding["bbox"]["bottom"] - preceding["bbox"]["top"]
        )
        vertical_gap = nearest["bbox"]["top"] - preceding["bbox"]["bottom"]
        adjacency_limit = max(20, int(0.75 * max(nearest_height, preceding_height)))
        if vertical_gap <= adjacency_limit:
            nearest_child_lines.append(preceding)
    nearest_child_lines.sort(
        key=lambda item: (item["bbox"]["top"], item["bbox"]["left"])
    )
    token_text = {
        word["token_id"]: word["text"]
        for line in header_candidates
        for word in line["raw_words"]
    }
    for item in nearest_child_lines:
        item["text"] = " ".join(token_text[token_id] for token_id in item["token_ids"])
    target_child_token_ids = list(
        dict.fromkeys(
            token_id
            for item in nearest_child_lines
            for token_id in item["token_ids"]
        )
    )
    payload = {
        # This index is a control key for the per-value inference call. It has
        # no period or parser-derived semantics.
        "target_value_index": record["target_value_index"],
        "candidate_anchor": record["candidate_anchor"],
        "source_evidence": {
            "rendering_policy": "RAW_TEMPORAL_HEADER_CANDIDATES_ABOVE_TARGET_ROW_TOP_TO_BOTTOM",
            "page": record["source_evidence"]["page"],
            "evidence_window_bbox": record["source_evidence"]["evidence_window_bbox"],
            "document_reporting_context": record["source_evidence"].get(
                "document_reporting_context"
            ),
            "target_geometry": {
                "value_index": target_index,
                "source_column_ordinal": target_ordinal,
                "source_bbox": target_value["source_bbox"],
            },
            "numeric_columns": [
                {
                    "source_column_ordinal": ordinal_by_value[value["value_index"]],
                    "value_index": value["value_index"],
                    "source_bbox": value["source_bbox"],
                }
                for value in record["candidate_anchor"]["ordered_values"]
            ],
            "target_child_header_token_ids": target_child_token_ids,
            "target_child_header_candidate_lines": nearest_child_lines,
            "ocr_lines": header_candidates,
        },
    }
    assert_model_payload_safe(payload)
    return payload


def render_stage1_prompt(template: str, record: dict[str, Any]) -> str:
    if template.count("{{PAYLOAD_JSON}}") != 1:
        raise ValueError("Stage 1 prompt must contain exactly one {{PAYLOAD_JSON}}")
    payload = canonical_json(build_stage1_payload(record))
    return template.replace("{{PAYLOAD_JSON}}", payload)


def render_stage2_prompt(
    template: str, record: dict[str, Any], stage1_result: dict[str, Any]
) -> str:
    if template.count("{{PAYLOAD_JSON}}") != 1:
        raise ValueError("Stage 2 prompt must contain exactly one {{PAYLOAD_JSON}}")
    if template.count("{{STAGE1_JSON}}") != 1:
        raise ValueError("Stage 2 prompt must contain exactly one {{STAGE1_JSON}}")
    payload = canonical_json(build_stage2_payload(record))
    stage1_context = {
        "status": stage1_result.get("status"),
        "statement_type": stage1_result.get("statement_type", "UNKNOWN"),
        "reason_code": stage1_result.get("reason_code"),
    }
    return (
        template.replace("{{PAYLOAD_JSON}}", payload)
        .replace("{{STAGE1_JSON}}", canonical_json(stage1_context))
        .replace("{{TARGET_VALUE_INDEX}}", str(record["target_value_index"]))
    )


def stage2_response_schema_for(record: dict[str, Any]) -> dict[str, Any]:
    """Bind the structured-output schema to the current target and row width."""
    schema = deepcopy(STAGE2_RESPONSE_SCHEMA)
    schema["properties"]["target_value_index"] = {"const": record["target_value_index"]}
    ordinal_by_value, _ = _column_layout(record)
    target_ordinal = ordinal_by_value[record["target_value_index"]]
    schema["properties"]["source_column_ordinal"] = {
        "oneOf": [{"const": target_ordinal}, {"type": "null"}],
    }
    child_token_ids = build_stage2_payload(record)["source_evidence"][
        "target_child_header_token_ids"
    ]
    if child_token_ids:
        schema["properties"]["child_header_token_ids"] = {
            "oneOf": [
                {
                    "type": "array",
                    "items": {"enum": child_token_ids},
                    "uniqueItems": True,
                    "minItems": 1,
                },
                {"type": "null"},
            ]
        }
    return schema


def evidence_tokens(record: dict[str, Any]) -> dict[str, dict[str, Any]]:
    output: dict[str, dict[str, Any]] = {}
    for line in record["source_evidence"]["ocr_lines"]:
        for word in line["raw_words"]:
            token_id = word["token_id"]
            if token_id in output:
                raise ValueError(f"duplicate evidence token: {token_id}")
            output[token_id] = {
                "token_id": token_id,
                "text": word["text"],
                "bbox": word["bbox"],
                "line_id": line["evidence_id"],
            }
    return output


def parse_json_object(content: str) -> dict[str, Any]:
    try:
        value = json.loads(content.strip())
    except json.JSONDecodeError as exc:
        raise ValueError(f"invalid JSON response: {exc}") from exc
    if not isinstance(value, dict):
        raise ValueError("model response must be a JSON object")
    return value


def _schema_errors(value: dict[str, Any], schema: dict[str, Any]) -> list[str]:
    validator = Draft202012Validator(schema, format_checker=FormatChecker())
    errors = []
    for error in sorted(validator.iter_errors(value), key=lambda item: list(item.path)):
        location = ".".join(str(item) for item in error.path) or "$"
        errors.append(f"{location}: {error.message}")
    return errors


def normalize_stage1_response(content: str, record: dict[str, Any]) -> dict[str, Any]:
    try:
        value = parse_json_object(content)
    except ValueError as exc:
        return {"status": "FAILED", "reason_code": "INVALID_JSON", "errors": [str(exc)]}
    errors = _schema_errors(value, STAGE1_RESPONSE_SCHEMA)
    presented = {
        word["token_id"]
        for line in build_stage1_payload(record)["source_evidence"]["ocr_lines"]
        for word in line["raw_words"]
    }
    unknown = sorted(set(value.get("evidence_token_ids", ())) - presented)
    if unknown:
        errors.append(f"unknown evidence tokens: {unknown}")
    if value.get("status") == "DETERMINED":
        if value.get("statement_type") == "UNKNOWN":
            errors.append("DETERMINED cannot use UNKNOWN statement_type")
        if not value.get("evidence_token_ids"):
            errors.append("DETERMINED requires at least one evidence token")
    if value.get("status") == "ABSTAIN" and value.get("statement_type") != "UNKNOWN":
        errors.append("ABSTAIN must use UNKNOWN statement_type")
    if errors:
        return {"status": "FAILED", "reason_code": "INVALID_STAGE1_OUTPUT", "errors": errors}
    return {
        "status": value["status"],
        "statement_type": value["statement_type"],
        "evidence_token_ids": value["evidence_token_ids"],
        "reason_code": value.get("reason_code"),
    }


def _center_x(bbox: dict[str, int]) -> float:
    return (bbox["left"] + bbox["right"]) / 2.0


def _center_y(bbox: dict[str, int]) -> float:
    return (bbox["top"] + bbox["bottom"]) / 2.0


def _union_bbox(items: Iterable[dict[str, Any]]) -> dict[str, int]:
    boxes = [item["bbox"] for item in items]
    if not boxes:
        raise ValueError("cannot construct bbox from no tokens")
    return {
        "left": min(box["left"] for box in boxes),
        "top": min(box["top"] for box in boxes),
        "right": max(box["right"] for box in boxes),
        "bottom": max(box["bottom"] for box in boxes),
    }


def _column_layout(record: dict[str, Any]) -> tuple[dict[int, int], list[tuple[float, float]]]:
    values = record["candidate_anchor"]["ordered_values"]
    ordered = sorted(values, key=lambda item: (_center_x(item["source_bbox"]), item["value_index"]))
    centers = [_center_x(item["source_bbox"]) for item in ordered]
    page_width = record["source_evidence"]["page"]["width"]
    window = record["source_evidence"]["evidence_window_bbox"]
    if len(centers) == 1:
        only = ordered[0]["source_bbox"]
        width = max(1.0, float(only["right"] - only["left"]))
        boundaries = [
            max(float(window["left"]), centers[0] - width),
            min(float(page_width), float(window["right"]), centers[0] + width),
        ]
    else:
        boundaries = [
            max(float(window["left"]), centers[0] - (centers[1] - centers[0]) / 2.0)
        ]
        boundaries.extend((left + right) / 2.0 for left, right in zip(centers, centers[1:]))
        boundaries.append(
            min(
                float(page_width),
                float(window["right"]),
                centers[-1] + (centers[-1] - centers[-2]) / 2.0,
            )
        )
    ordinal_by_value = {item["value_index"]: ordinal for ordinal, item in enumerate(ordered)}
    windows = [(boundaries[index], boundaries[index + 1]) for index in range(len(ordered))]
    return ordinal_by_value, windows


def _header_geometry_errors(
    record: dict[str, Any], parent_ids: list[str], child_ids: list[str], ordinal: int
) -> list[str]:
    tokens = evidence_tokens(record)
    row_bbox = record["candidate_anchor"]["row_bbox"]
    row_center_y = _center_y(row_bbox)
    values = record["candidate_anchor"]["ordered_values"]
    numeric_left = min(value["source_bbox"]["left"] for value in values)
    numeric_right = max(value["source_bbox"]["right"] for value in values)
    _, windows = _column_layout(record)
    column_left, column_right = windows[ordinal]
    errors: list[str] = []

    for label, token_ids in (("parent", parent_ids), ("child", child_ids)):
        if not token_ids:
            continue
        selected = [tokens[token_id] for token_id in token_ids]
        bbox = _union_bbox(selected)
        if _center_y(bbox) >= row_center_y:
            errors.append(f"{label} header is not above the target row")
        if label == "child":
            if bbox["right"] < column_left or bbox["left"] > column_right:
                errors.append("child header does not intersect target numeric column")
            outside = [
                token["token_id"]
                for token in selected
                if not column_left <= _center_x(token["bbox"]) <= column_right
            ]
            if outside:
                errors.append(
                    f"child header contains tokens outside target numeric column: {outside}"
                )
        elif bbox["right"] < numeric_left or bbox["left"] > numeric_right:
            errors.append("parent header does not intersect numeric table span")
    if parent_ids and child_ids:
        parent_bbox = _union_bbox([tokens[token_id] for token_id in parent_ids])
        child_bbox = _union_bbox([tokens[token_id] for token_id in child_ids])
        parent_height = max(1, parent_bbox["bottom"] - parent_bbox["top"])
        child_height = max(1, child_bbox["bottom"] - child_bbox["top"])
        vertical_gap = child_bbox["top"] - parent_bbox["bottom"]
        parent_scope_limit = max(40, 2 * max(parent_height, child_height))
        if parent_bbox["top"] >= child_bbox["top"]:
            errors.append("parent header is not above the child header")
        elif vertical_gap > parent_scope_limit:
            errors.append("parent header is too far above the child header for verified scope")
    return errors


def _normalize_period(period: dict[str, Any]) -> dict[str, Any]:
    kind = period.get("type")
    if kind == "POINT_IN_TIME":
        value = date.fromisoformat(period["date"]).isoformat()
        return {"type": kind, "date": value}
    if kind == "RANGE":
        start = date.fromisoformat(period["start"])
        end = date.fromisoformat(period["end"])
        if start >= end:
            raise ValueError("range start must be before end")
        return {"type": kind, "start": start.isoformat(), "end": end.isoformat()}
    raise ValueError(f"unsupported period type: {kind}")


def _fold_text(value: str) -> str:
    value = value.replace("Đ", "D").replace("đ", "d")
    value = "".join(
        character
        for character in unicodedata.normalize("NFKD", value)
        if not unicodedata.combining(character)
    )
    return re.sub(r"\s+", " ", value.lower()).strip()


def _dates_in_text(value: str) -> set[date]:
    output: set[date] = set()
    for day, month, year in re.findall(
        r"(?<!\d)(\d{1,2})\s*[./tT-]\s*(\d{1,2})\s*[./tT-]\s*(\d{2,4})(?!\d)",
        value,
    ):
        normalized_year = int(year)
        if normalized_year < 100:
            normalized_year += 2000
        try:
            output.add(date(normalized_year, int(month), int(day)))
        except ValueError:
            continue
    for year, month, day in re.findall(
        r"(?<!\d)(\d{4})\s*[./-]\s*(\d{1,2})\s*[./-]\s*(\d{1,2})(?!\d)",
        value,
    ):
        try:
            output.add(date(int(year), int(month), int(day)))
        except ValueError:
            continue
    return output


def _add_months_back(end: date, months: int) -> date:
    start_month_index = end.year * 12 + end.month - months
    return date(start_month_index // 12, start_month_index % 12 + 1, 1)


def _shift_year(value: date, years: int) -> date | None:
    try:
        return value.replace(year=value.year + years)
    except ValueError:
        return None


def _relative_period_supported(
    period: dict[str, Any], folded_header: str, record: dict[str, Any]
) -> bool:
    """Validate a relative source header against shared document metadata.

    Document reporting context is an upstream source attribute shared with
    SG-STR.  It may resolve a source-visible relative expression, but it may
    not create a period when the cited header has no such expression.
    """
    context = record.get("source_evidence", {}).get("document_reporting_context")
    if not isinstance(context, dict):
        return False
    if context.get("provenance") != "VERIFIED_DOCUMENT_METADATA_BEFORE_METHOD_INFERENCE":
        return False
    if context.get("allowed_use") != "RESOLVE_SOURCE_VISIBLE_RELATIVE_TEMPORAL_EXPRESSIONS_ONLY":
        return False
    detail = context.get("reporting_period") or {}
    try:
        start = date.fromisoformat(str(detail["start"]))
        end = date.fromisoformat(str(detail["end"]))
        year = int(detail["year"])
    except (KeyError, TypeError, ValueError):
        return False

    if period["type"] == "POINT_IN_TIME":
        target = date.fromisoformat(period["date"])
        if re.search(r"\bso\s+cuoi\s+nam\s+truoc\b", folded_header):
            return target == date(year - 1, 12, 31)
        if re.search(r"\bso\s+cuoi\s+ky\b", folded_header):
            return target == end
        if re.search(r"\bso\s+dau\s+nam\b", folded_header):
            return target == date(year, 1, 1)
        if re.search(r"\bso\s+dau\s+ky\b", folded_header):
            return target == start
        return False

    target_start = date.fromisoformat(period["start"])
    target_end = date.fromisoformat(period["end"])
    if re.search(r"\b(?:ky\s+nay|nam\s+nay)\b", folded_header):
        return target_start == start and target_end == end
    if re.search(r"\b(?:cung\s+ky\s+nam\s+truoc|ky\s+truoc|nam\s+truoc)\b", folded_header):
        previous_start = _shift_year(start, -1)
        previous_end = _shift_year(end, -1)
        return (
            previous_start is not None
            and previous_end is not None
            and target_start == previous_start
            and target_end == previous_end
        )
    return False


def _period_supported_by_evidence(
    period: dict[str, Any], token_ids: list[str], tokens: dict[str, dict[str, Any]],
    record: dict[str, Any],
) -> bool:
    selected = sorted(
        (tokens[token_id] for token_id in token_ids),
        key=lambda item: (item["line_id"], item["bbox"]["left"], item["token_id"]),
    )
    text = " ".join(item["text"] for item in selected)
    folded = _fold_text(text)
    if _relative_period_supported(period, folded, record):
        return True
    explicit_dates = _dates_in_text(text)
    if period["type"] == "POINT_IN_TIME":
        return date.fromisoformat(period["date"]) in explicit_dates

    start = date.fromisoformat(period["start"])
    end = date.fromisoformat(period["end"])
    if start in explicit_dates and end in explicit_dates:
        return True

    quarter_match = re.search(
        r"(?:quy|q)\s*(?:0?([1-4])|([ivx]{1,3}))\D{0,12}(20\d{2})",
        folded,
    )
    if quarter_match:
        if quarter_match.group(1):
            quarter_number = int(quarter_match.group(1))
        else:
            roman = quarter_match.group(2)
            quarter_number = {"i": 1, "ii": 2, "iii": 3, "iv": 4}.get(roman, 0)
        year = int(quarter_match.group(3))
        quarter_start_month = (quarter_number - 1) * 3 + 1
        quarter_end_month = quarter_start_month + 2
        quarter_end_day = {3: 31, 6: 30, 9: 30, 12: 31}[quarter_end_month]
        if start == date(year, quarter_start_month, 1) and end == date(year, quarter_end_month, quarter_end_day):
            return True

    duration_match = re.search(r"\b(3|6|9|12)\s*thang\b", folded)
    if duration_match and end in explicit_dates:
        months = int(duration_match.group(1))
        if start == _add_months_back(end, months):
            return True

    if re.search(r"(?:luy ke|tu dau nam|dau nam)", folded) and end in explicit_dates:
        if start == date(end.year, 1, 1):
            return True

    first_half_match = re.search(r"(?:6|sau)\s*thang\s*dau\s*nam\s*(20\d{2})", folded)
    if first_half_match:
        year = int(first_half_match.group(1))
        if start == date(year, 1, 1) and end == date(year, 6, 30):
            return True

    year_match = re.search(r"\bnam\s*(20\d{2})\b", folded)
    if year_match:
        year = int(year_match.group(1))
        if start == date(year, 1, 1) and end == date(year, 12, 31):
            return True
    return False


def _point_semantics_supported(
    record: dict[str, Any], token_ids: list[str], tokens: dict[str, dict[str, Any]]
) -> bool:
    selected = sorted(
        (tokens[token_id] for token_id in token_ids),
        key=lambda item: (item["line_id"], item["bbox"]["left"], item["token_id"]),
    )
    cited_text = " ".join(item["text"] for item in selected)
    payload = build_stage2_payload(record)
    candidate_ids = payload["source_evidence"]["target_child_header_token_ids"]
    candidate_text = " ".join(
        tokens[token_id]["text"] for token_id in candidate_ids if token_id in tokens
    )
    folded = _fold_text(f"{cited_text} {candidate_text}")
    if re.search(
        r"\b(?:so\s+cuoi\s+ky|so\s+dau\s+nam|so\s+dau\s+ky|so\s+cuoi\s+nam\s+truoc)\b",
        folded,
    ):
        return True
    if re.search(r"\b(?:tai\s+ngay|tai\s+thoi\s+diem|so\s+du\s+tai)\b", folded):
        return True
    if len(_dates_in_text(candidate_text)) >= 2:
        return False
    range_cue = re.search(
        r"\b(?:quy|quarter|giai\s+doan|luy\s*ke|dau\s*nam|ket\s*thuc|cho\s+ky)\b"
        r"|\btu\b.*\bden\b"
        r"|\b(?:3|6|9|12|ba|sau|chin|muoi\s+hai)\s*thang\b",
        folded,
    )
    if range_cue:
        return False
    # A bare date is accepted as an endpoint only when the closest column-header
    # candidates contain no duration/range cue. This covers balance/note tables
    # whose columns are explicit dates without defaulting an end-date header in
    # a duration table to POINT_IN_TIME.
    return bool(_dates_in_text(cited_text))


def _failure_category(
    format_errors: list[str], semantic_errors: list[str]
) -> str | None:
    if format_errors:
        return "OUTPUT_SCHEMA_INVALID"
    joined = " | ".join(semantic_errors)
    if "unknown evidence tokens" in joined:
        return "EVIDENCE_TOKEN_INVALID"
    if "outside target child candidates" in joined:
        return "CHILD_CANDIDATE_INVALID"
    if "header" in joined and (
        "not above" in joined or "column" in joined or "table span" in joined
    ):
        return "HEADER_GEOMETRY_INVALID"
    if "POINT_IN_TIME semantics" in joined:
        return "POINT_SEMANTICS_UNSUPPORTED"
    if "canonical period is not supported" in joined:
        return "TEMPORAL_NORMALIZATION_UNSUPPORTED"
    if semantic_errors:
        return "OTHER_SEMANTIC_INVALID"
    return None


def normalize_stage2_response(
    content: str, record: dict[str, Any], sample_index: int
) -> dict[str, Any]:
    base = {"sample_index": sample_index, "raw_response": content}
    try:
        value = parse_json_object(content)
    except ValueError as exc:
        return {
            **base,
            "valid": False,
            "decision": "INVALID",
            "reason_code": "INVALID_JSON",
            "invalid_kind": "TECHNICAL",
            "failure_category": "OUTPUT_JSON_INVALID",
            "errors": [str(exc)],
        }

    format_errors = _schema_errors(value, STAGE2_RESPONSE_SCHEMA)
    semantic_errors: list[str] = []
    target_index = record["target_value_index"]
    if value.get("target_value_index") != target_index:
        semantic_errors.append(
            f"target_value_index mismatch: {value.get('target_value_index')} != {target_index}"
        )

    if value.get("status") == "ABSTAIN":
        if value.get("reason_code") not in ABSTAIN_REASONS:
            semantic_errors.append("ABSTAIN requires a valid reason_code")
        for field in (
            "source_column_ordinal",
            "parent_header_token_ids",
            "child_header_token_ids",
            "canonical_period",
        ):
            if value.get(field) is not None:
                semantic_errors.append(f"ABSTAIN requires {field}=null")
        if value.get("evidence_token_ids"):
            semantic_errors.append("ABSTAIN requires empty evidence_token_ids")
        errors = format_errors + semantic_errors
        if errors:
            return {
                **base,
                "valid": False,
                "decision": "INVALID",
                "reason_code": "INVALID_STAGE2_OUTPUT",
                "invalid_kind": "TECHNICAL" if format_errors else "SEMANTIC",
                "failure_category": _failure_category(format_errors, semantic_errors),
                "errors": errors,
            }
        return {
            **base,
            "valid": True,
            "decision": "ABSTAIN",
            "reason_code": value["reason_code"],
            "mapping": None,
            "failure_category": None,
            "errors": [],
        }

    tokens = evidence_tokens(record)
    presented_ids = {
        word["token_id"]
        for line in build_stage2_payload(record)["source_evidence"]["ocr_lines"]
        for word in line["raw_words"]
    }
    original_evidence_ids = list(value.get("evidence_token_ids") or [])
    parent_ids = list(value.get("parent_header_token_ids") or [])
    child_ids = list(value.get("child_header_token_ids") or [])
    evidence_ids = list(dict.fromkeys(original_evidence_ids + parent_ids + child_ids))
    normalization_notes = []
    if evidence_ids != original_evidence_ids:
        normalization_notes.append("EVIDENCE_UNION_COMPLETED_FROM_HEADER_CITATIONS")
    cited_ids = set(evidence_ids) | set(parent_ids) | set(child_ids)
    unknown_ids = sorted(cited_ids - presented_ids)
    if unknown_ids:
        semantic_errors.append(f"unknown evidence tokens: {unknown_ids}")
    if not evidence_ids:
        semantic_errors.append("MAPPED requires at least one evidence token")
    if not child_ids:
        semantic_errors.append("MAPPED requires a target child header citation")
    allowed_child_ids = set(
        build_stage2_payload(record)["source_evidence"][
            "target_child_header_token_ids"
        ]
    )
    outside_child_candidates = sorted(set(child_ids) - allowed_child_ids)
    if outside_child_candidates:
        semantic_errors.append(
            "child header contains tokens outside target child candidates: "
            f"{outside_child_candidates}"
        )
    ordinal_by_value, windows = _column_layout(record)
    expected_ordinal = ordinal_by_value.get(target_index)
    ordinal = value.get("source_column_ordinal")
    if not isinstance(ordinal, int) or not 0 <= ordinal < len(windows):
        semantic_errors.append("source_column_ordinal is outside the row numeric columns")
    elif ordinal != expected_ordinal:
        semantic_errors.append(
            f"source_column_ordinal={ordinal} does not match target bbox ordinal={expected_ordinal}"
        )
    if not unknown_ids and isinstance(ordinal, int) and 0 <= ordinal < len(windows):
        semantic_errors.extend(_header_geometry_errors(record, parent_ids, child_ids, ordinal))

    try:
        period = _normalize_period(value.get("canonical_period") or {})
    except (KeyError, TypeError, ValueError) as exc:
        semantic_errors.append(f"invalid canonical period: {exc}")
        period = None

    if period is not None and not unknown_ids:
        header_evidence_ids = list(dict.fromkeys(parent_ids + child_ids))
        if not _period_supported_by_evidence(period, header_evidence_ids, tokens, record):
            semantic_errors.append("canonical period is not supported by cited source tokens")
        elif period["type"] == "POINT_IN_TIME" and not _point_semantics_supported(
            record, header_evidence_ids, tokens
        ):
            semantic_errors.append(
                "POINT_IN_TIME semantics are not supported by the target header context"
            )

    if value.get("reason_code") is not None:
        semantic_errors.append("MAPPED requires reason_code=null")
    errors = format_errors + semantic_errors
    if errors:
        return {
            **base,
            "valid": False,
            "decision": "INVALID",
            "reason_code": "INVALID_STAGE2_OUTPUT",
            "invalid_kind": "TECHNICAL" if format_errors else "SEMANTIC",
            "failure_category": _failure_category(format_errors, semantic_errors),
            "errors": errors,
        }

    return {
        **base,
        "valid": True,
        "decision": "MAPPED",
        "reason_code": None,
        "mapping": {
            "value_index": target_index,
            "source_column_ordinal": ordinal,
            "parent_header_token_ids": parent_ids,
            "child_header_token_ids": child_ids,
            "canonical_period": period,
            "evidence_token_ids": evidence_ids,
        },
        "normalization_notes": normalization_notes,
        "failure_category": None,
        "errors": [],
    }


def _mapping_signature(mapping: dict[str, Any]) -> tuple[Any, ...]:
    return (
        mapping["source_column_ordinal"],
        canonical_json(mapping["canonical_period"]),
    )


def vote_stage2_samples(samples: list[dict[str, Any]]) -> dict[str, Any]:
    if not samples:
        raise ValueError("vote requires samples")
    valid = [sample for sample in samples if sample.get("valid")]
    if len(valid) < 2:
        has_semantic_invalid = any(
            sample.get("invalid_kind") == "SEMANTIC" for sample in samples
        )
        return {
            "status": "ABSTAIN" if has_semantic_invalid else "FAILED",
            "reason_code": (
                "INVALID_SOURCE_GROUNDING"
                if has_semantic_invalid
                else "INSUFFICIENT_VALID_SAMPLES"
            ),
            "agreement": "DISPUTED",
            "selected_sample_index": None,
            "mapping": None,
            "valid_sample_count": len(valid),
        }

    groups: dict[tuple[Any, ...], list[dict[str, Any]]] = defaultdict(list)
    for sample in valid:
        if sample["decision"] == "MAPPED":
            key = ("MAPPED", *_mapping_signature(sample["mapping"]))
        else:
            key = ("ABSTAIN", sample["reason_code"])
        groups[key].append(sample)

    winning_key, winners = max(
        groups.items(), key=lambda item: (len(item[1]), canonical_json(item[0]))
    )
    if len(winners) < 2:
        return {
            "status": "ABSTAIN",
            "reason_code": "DISPUTED_SAMPLES",
            "agreement": "DISPUTED",
            "selected_sample_index": None,
            "mapping": None,
            "valid_sample_count": len(valid),
        }

    agreement = "UNANIMOUS" if len(winners) == len(samples) == 3 else "MAJORITY"
    if winning_key[0] == "ABSTAIN":
        return {
            "status": "ABSTAIN",
            "reason_code": winning_key[1],
            "agreement": agreement,
            "selected_sample_index": None,
            "mapping": None,
            "valid_sample_count": len(valid),
        }

    selected = sorted(
        winners,
        key=lambda item: (-len(item["mapping"]["evidence_token_ids"]), item["sample_index"]),
    )[0]
    return {
        "status": "MAPPED",
        "reason_code": None,
        "agreement": agreement,
        "selected_sample_index": selected["sample_index"],
        "mapping": selected["mapping"],
        "valid_sample_count": len(valid),
    }


def _header_from_tokens(
    token_ids: list[str], tokens: dict[str, dict[str, Any]]
) -> dict[str, Any] | None:
    if not token_ids:
        return None
    selected = sorted(
        (tokens[token_id] for token_id in token_ids),
        key=lambda item: (item["line_id"], item["bbox"]["left"], item["token_id"]),
    )
    return {
        "raw_text": " ".join(item["text"] for item in selected),
        "evidence_token_ids": [item["token_id"] for item in selected],
    }


def materialize_mapping(record: dict[str, Any], mapping: dict[str, Any]) -> dict[str, Any]:
    values = {
        value["value_index"]: value
        for value in record["candidate_anchor"]["ordered_values"]
    }
    value_index = mapping["value_index"]
    tokens = evidence_tokens(record)
    return {
        "value_index": value_index,
        "raw_value": values[value_index]["raw_value"],
        "source_column_ordinal": mapping["source_column_ordinal"],
        "parent_header": _header_from_tokens(mapping["parent_header_token_ids"], tokens),
        "child_header": _header_from_tokens(mapping["child_header_token_ids"], tokens),
        "canonical_period": mapping["canonical_period"],
        "evidence_token_ids": list(dict.fromkeys(mapping["evidence_token_ids"])),
    }


def aggregate_record_output(
    stage1_record: dict[str, Any],
    stage1_result: dict[str, Any],
    value_runs: list[dict[str, Any]],
    generation: dict[str, Any],
    sampling: dict[str, Any],
) -> dict[str, Any]:
    record_id = stage1_record["record_id"]
    expected_values = {
        value["value_index"]
        for value in stage1_record["candidate_anchor"]["ordered_values"]
    }
    run_indexes = [item["target_value_index"] for item in value_runs]
    if set(run_indexes) != expected_values or len(run_indexes) != len(set(run_indexes)):
        raise ValueError(f"{record_id}: value run coverage is incomplete or duplicated")

    final_mappings = []
    for item in sorted(value_runs, key=lambda value: value["target_value_index"]):
        if item["vote"]["status"] == "MAPPED":
            final_mappings.append(materialize_mapping(item["input_record"], item["vote"]["mapping"]))

    failed_indexes = [
        item["target_value_index"]
        for item in value_runs
        if item["vote"]["status"] == "FAILED"
    ]
    abstained_indexes = [
        item["target_value_index"]
        for item in value_runs
        if item["vote"]["status"] == "ABSTAIN"
    ]
    mapped_indexes = [mapping["value_index"] for mapping in final_mappings]
    mapped_ordinals = [mapping["source_column_ordinal"] for mapping in final_mappings]
    unique_column_mapping = len(mapped_ordinals) == len(set(mapped_ordinals))

    if failed_indexes:
        reconstruction_status = "FAILED"
        reconstruction_reason = "VALUE_TECHNICAL_FAILURE"
    elif set(mapped_indexes) == expected_values:
        reconstruction_status = "COMPLETE"
        reconstruction_reason = None
    else:
        reconstruction_status = "ABSTAIN"
        reconstruction_reason = "INCOMPLETE_ROW_MAPPING"

    stage2_summary = []
    agreement_rows = []
    for item in sorted(value_runs, key=lambda value: value["target_value_index"]):
        vote = item["vote"]
        sample_summaries = [
            {
                "sample_index": sample["sample_index"],
                "valid": sample["valid"],
                "decision": sample["decision"],
                "reason_code": sample.get("reason_code"),
                "invalid_kind": sample.get("invalid_kind"),
                "failure_category": sample.get("failure_category"),
                "errors": sample.get("errors", []),
                "normalization_notes": sample.get("normalization_notes", []),
            }
            for sample in item["samples"]
        ]
        stage2_summary.append({
            "target_value_index": item["target_value_index"],
            "status": vote["status"],
            "reason_code": vote["reason_code"],
            "selected_sample_index": vote["selected_sample_index"],
            "valid_sample_count": vote["valid_sample_count"],
            "samples": sample_summaries,
        })
        agreement_rows.append({
            "target_value_index": item["target_value_index"],
            "level": vote["agreement"],
        })

    return {
        "schema_version": "temporal_recovery_output_v1",
        "record_id": record_id,
        "chunk_id": stage1_record.get("chunk_id"),
        "comparison_population": stage1_record.get("comparison_population"),
        "method": "QWEN3_4B_C2",
        "source_reconstruction": {
            "status": reconstruction_status,
            "reason": reconstruction_reason,
            "value_period_mappings": final_mappings,
        },
        "stage1": stage1_result,
        "stage2": {"values": stage2_summary},
        "generation": generation,
        "sampling": sampling,
        "agreement": {
            "per_value": agreement_rows,
            "counts": dict(Counter(item["level"] for item in agreement_rows)),
        },
        "validation": {
            "json_schema_valid": True,
            "value_count_matches": set(run_indexes) == expected_values,
            "unique_column_mapping": unique_column_mapping,
            "evidence_ids_exist": True,
            "period_format_valid": True,
            "no_sealed_data_access": True,
            "mapped_value_indexes": mapped_indexes,
            "abstained_value_indexes": abstained_indexes,
            "failed_value_indexes": failed_indexes,
        },
    }


def failed_record_output(
    stage1_record: dict[str, Any],
    stage1_result: dict[str, Any],
    generation: dict[str, Any],
    sampling: dict[str, Any],
) -> dict[str, Any]:
    expected = [
        value["value_index"]
        for value in stage1_record["candidate_anchor"]["ordered_values"]
    ]
    return {
        "schema_version": "temporal_recovery_output_v1",
        "record_id": stage1_record["record_id"],
        "chunk_id": stage1_record.get("chunk_id"),
        "comparison_population": stage1_record.get("comparison_population"),
        "method": "QWEN3_4B_C2",
        "source_reconstruction": {
            "status": "FAILED",
            "reason": "STAGE1_TECHNICAL_FAILURE",
            "value_period_mappings": [],
        },
        "stage1": stage1_result,
        "stage2": {"values": []},
        "generation": generation,
        "sampling": sampling,
        "agreement": {"per_value": [], "counts": {}},
        "validation": {
            "json_schema_valid": True,
            "value_count_matches": False,
            "unique_column_mapping": True,
            "evidence_ids_exist": True,
            "period_format_valid": True,
            "no_sealed_data_access": True,
            "mapped_value_indexes": [],
            "abstained_value_indexes": [],
            "failed_value_indexes": expected,
        },
    }


def validate_final_output(record: dict[str, Any], schema_path: Path) -> list[str]:
    schema = read_json(schema_path)
    return _schema_errors(record, schema)


def config_fingerprint(config: dict[str, Any], stage1_prompt: str, stage2_prompt: str) -> str:
    material = {
        "config": config,
        "stage1_prompt_sha256": sha256_text(stage1_prompt),
        "stage2_prompt_sha256": sha256_text(stage2_prompt),
    }
    return sha256_text(canonical_json(material))
