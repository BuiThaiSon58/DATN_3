#!/usr/bin/env python3
"""Validate integrity, joins, geometry, leakage controls, and evaluation readiness."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from collections import Counter
from datetime import date
from pathlib import Path

from _input_paths import benchmark_input_path
from typing import Any, Iterable

from jsonschema import Draft202012Validator, FormatChecker


FORBIDDEN_QWEN_KEYS = {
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


def project_root() -> Path:
    return Path(__file__).resolve().parents[3]


def benchmark_root() -> Path:
    return Path(__file__).resolve().parents[1]


def read_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        raise FileNotFoundError(path)
    records: list[dict[str, Any]] = []
    with path.open("r", encoding="utf-8-sig") as handle:
        for line_number, line in enumerate(handle, 1):
            if not line.strip():
                continue
            try:
                records.append(json.loads(line))
            except json.JSONDecodeError as exc:
                raise ValueError(f"{path}:{line_number}: invalid JSON: {exc}") from exc
    return records


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def duplicates(values: Iterable[Any]) -> list[Any]:
    counts = Counter(values)
    return sorted(value for value, count in counts.items() if count > 1)


def json_path(parts: Iterable[Any]) -> str:
    return ".".join(str(part) for part in parts) or "$"


def validate_schema(
    records: list[dict[str, Any]], schema_path: Path, label: str, errors: list[str]
) -> None:
    schema = read_json(schema_path)
    validator = Draft202012Validator(schema, format_checker=FormatChecker())
    for record in records:
        record_id = record.get("record_id", "UNKNOWN")
        for error in sorted(validator.iter_errors(record), key=lambda item: list(item.path)):
            errors.append(
                f"{label}:{record_id}:{json_path(error.path)}: schema violation: {error.message}"
            )


def bbox_error(bbox: Any, width: int, height: int) -> str | None:
    if not isinstance(bbox, dict):
        return "bbox is not an object"
    keys = ("left", "top", "right", "bottom")
    if any(not isinstance(bbox.get(key), int) for key in keys):
        return "bbox coordinates must be integers"
    if bbox["left"] < 0 or bbox["top"] < 0:
        return "bbox starts outside the page"
    if bbox["right"] <= bbox["left"] or bbox["bottom"] <= bbox["top"]:
        return "bbox has non-positive width or height"
    if bbox["right"] > width or bbox["bottom"] > height:
        return f"bbox exceeds page bounds {width}x{height}"
    return None


def bbox_contains(outer: dict[str, int], inner: dict[str, int]) -> bool:
    return (
        outer["left"] <= inner["left"]
        and outer["top"] <= inner["top"]
        and outer["right"] >= inner["right"]
        and outer["bottom"] >= inner["bottom"]
    )


def check_period(period: dict[str, Any], prefix: str, errors: list[str]) -> None:
    kind = period.get("type")
    try:
        if kind == "POINT_IN_TIME":
            date.fromisoformat(period["date"])
        elif kind == "RANGE":
            start = date.fromisoformat(period["start"])
            end = date.fromisoformat(period["end"])
            if start > end:
                errors.append(f"{prefix}: RANGE start is after end")
        elif kind == "YEAR":
            start = date.fromisoformat(period["start"])
            end = date.fromisoformat(period["end"])
            if start > end:
                errors.append(f"{prefix}: YEAR start is after end")
        else:
            errors.append(f"{prefix}: unsupported period type {kind!r}")
    except (KeyError, TypeError, ValueError) as exc:
        errors.append(f"{prefix}: malformed period: {exc}")


def check_initial_period(period: dict[str, Any], prefix: str, errors: list[str]) -> None:
    """Validate parser output without treating parser errors as Gold errors.

    Initial provenance is an observed system output and may legitimately be
    UNKNOWN or contain a reversed range.  Those states are benchmark inputs to
    be evaluated, whereas Gold and method predictions remain strictly valid.
    """
    kind = period.get("type")
    try:
        if kind == "POINT_IN_TIME":
            date.fromisoformat(period["date"])
        elif kind in {"RANGE", "YEAR"}:
            date.fromisoformat(period["start"])
            date.fromisoformat(period["end"])
        elif kind == "UNKNOWN":
            return
        else:
            errors.append(f"{prefix}: unsupported initial period type {kind!r}")
    except (KeyError, TypeError, ValueError) as exc:
        errors.append(f"{prefix}: malformed initial period: {exc}")


def walk_keys_and_strings(value: Any, path: tuple[Any, ...] = ()) -> Iterable[tuple[str, tuple[Any, ...], Any]]:
    if isinstance(value, dict):
        for key, child in value.items():
            yield "key", path + (key,), key
            yield from walk_keys_and_strings(child, path + (key,))
    elif isinstance(value, list):
        for index, child in enumerate(value):
            yield from walk_keys_and_strings(child, path + (index,))
    elif isinstance(value, str):
        yield "string", path, value


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--benchmark-root", type=Path, default=benchmark_root())
    args = parser.parse_args()
    bench = args.benchmark_root.resolve()
    root = project_root().resolve()
    errors: list[str] = []
    warnings: list[str] = []

    paths = {
        "input": bench / "inputs" / "temporal_recovery_input.jsonl",
        "stage1": bench / "inputs" / "qwen_stage1_input.jsonl",
        "stage2": bench / "inputs" / "qwen_stage2_input.jsonl",
        "extracted": bench / "data/development/extracted/extracted_provenance.jsonl",
        "gold": bench / "data/development/gold/value_period_gold.jsonl",
        "registry": bench / "data/development/source" / "benchmark_records.jsonl",
        "pdf_manifest": bench / "data/development/source" / "pdf_manifest.jsonl",
        "sgstr": bench / "predictions" / "sgstr_output.jsonl",
        "qwen": bench / "predictions" / "qwen3_4b_output.jsonl",
        "manifest": bench / "manifest.json",
    }
    try:
        data = {name: read_jsonl(path) for name, path in paths.items() if name != "manifest"}
        manifest = read_json(paths["manifest"])
    except (FileNotFoundError, ValueError, json.JSONDecodeError) as exc:
        print(f"VALIDATION FAILED: {exc}", file=sys.stderr)
        return 1

    schemas = bench / "schemas"
    validate_schema(data["input"], schemas / "temporal_recovery_input.schema.json", "input", errors)
    validate_schema(data["extracted"], schemas / "extracted_provenance.schema.json", "extracted", errors)
    validate_schema(data["gold"], schemas / "value_period_gold.schema.json", "gold", errors)
    for label in ("sgstr", "qwen"):
        validate_schema(data[label], schemas / "temporal_recovery_output.schema.json", label, errors)

    id_sets: dict[str, set[str]] = {}
    for label in ("input", "extracted", "gold"):
        ids = [record.get("record_id") for record in data[label]]
        for duplicate in duplicates(ids):
            errors.append(f"{label}:{duplicate}: duplicate record_id")
        id_sets[label] = set(ids)
    complete_registry = [
        record for record in data["registry"] if record.get("source_context_status") == "COMPLETE"
    ]
    registry_ids = [record.get("record_id") for record in data["registry"]]
    for duplicate in duplicates(registry_ids):
        errors.append(f"registry:{duplicate}: duplicate record_id")
    id_sets["registry"] = {record.get("record_id") for record in complete_registry}
    if len({frozenset(ids) for ids in id_sets.values()}) != 1:
        errors.append(f"joins: record_id sets differ: { {key: sorted(value) for key, value in id_sets.items()} }")

    input_by_id = {record["record_id"]: record for record in data["input"]}
    evidence_by_id: dict[str, set[str]] = {}
    value_by_id: dict[str, dict[int, str]] = {}
    for record in data["input"]:
        record_id = record["record_id"]
        page = record["source_evidence"]["page"]
        width, height = int(page["width"]), int(page["height"])
        evidence_window = record["source_evidence"]["evidence_window_bbox"]
        bbox_locations = [
            ("candidate_anchor.row_bbox", record["candidate_anchor"]["row_bbox"]),
            ("source_evidence.evidence_window_bbox", record["source_evidence"]["evidence_window_bbox"]),
        ]
        values = record["candidate_anchor"]["ordered_values"]
        indexes = [value["value_index"] for value in values]
        if duplicates(indexes):
            errors.append(f"input:{record_id}:candidate_anchor.ordered_values: duplicate value_index")
        if indexes != list(range(len(indexes))):
            errors.append(f"input:{record_id}:value_index must be contiguous and ordered from zero")
        value_by_id[record_id] = {value["value_index"]: value["raw_value"] for value in values}
        for index, value in enumerate(values):
            bbox_locations.append((f"candidate_anchor.ordered_values.{index}.source_bbox", value["source_bbox"]))
        line_ids: list[str] = []
        token_ids: list[str] = []
        for line_index, line in enumerate(record["source_evidence"]["ocr_lines"]):
            line_ids.append(line["evidence_id"])
            bbox_locations.append((f"source_evidence.ocr_lines.{line_index}.bbox", line["bbox"]))
            if not bbox_contains(evidence_window, line["bbox"]):
                errors.append(
                    f"input:{record_id}:source_evidence.ocr_lines.{line_index}.bbox: "
                    "line is outside evidence_window_bbox"
                )
            for token_index, token in enumerate(line["raw_words"]):
                token_ids.append(token["token_id"])
                bbox_locations.append(
                    (f"source_evidence.ocr_lines.{line_index}.raw_words.{token_index}.bbox", token["bbox"])
                )
                if not bbox_contains(line["bbox"], token["bbox"]):
                    errors.append(
                        f"input:{record_id}:source_evidence.ocr_lines.{line_index}."
                        f"raw_words.{token_index}.bbox: token is outside line bbox"
                    )
        for duplicate in duplicates(line_ids):
            errors.append(f"input:{record_id}: duplicate OCR evidence_id {duplicate}")
        for duplicate in duplicates(token_ids):
            errors.append(f"input:{record_id}: duplicate OCR token_id {duplicate}")
        evidence_by_id[record_id] = set(token_ids)
        for location, bbox in bbox_locations:
            reason = bbox_error(bbox, width, height)
            if reason:
                errors.append(f"input:{record_id}:{location}: {reason}")

    extracted_by_id = {record["record_id"]: record for record in data["extracted"]}
    for record_id, record in extracted_by_id.items():
        indexes = [mapping["value_index"] for mapping in record["initial_value_period_mappings"]]
        if duplicates(indexes):
            errors.append(f"extracted:{record_id}: duplicate value_index")
        if set(indexes) != set(value_by_id.get(record_id, {})):
            errors.append(f"extracted:{record_id}: value_index set differs from common input")
        for mapping in record["initial_value_period_mappings"]:
            check_initial_period(
                mapping["initial_period"],
                f"extracted:{record_id}:value_index={mapping['value_index']}",
                errors,
            )

    for record in data["gold"]:
        record_id = record["record_id"]
        mappings = record["gold_value_period_mappings"]
        indexes = [mapping["value_index"] for mapping in mappings]
        if duplicates(indexes):
            errors.append(f"gold:{record_id}: duplicate value_index")
        if record["annotation_status"] == "HUMAN_APPROVED" and set(indexes) != set(value_by_id.get(record_id, {})):
            errors.append(f"gold:{record_id}: approved Gold must map every input value exactly once")
        for mapping in mappings:
            check_period(mapping["canonical_period"], f"gold:{record_id}:value_index={mapping['value_index']}", errors)
            for header_name in ("parent_header", "child_header"):
                header = mapping.get(header_name)
                if header:
                    for token_id in header.get("evidence_token_ids", []):
                        if token_id not in evidence_by_id.get(record_id, set()):
                            errors.append(f"gold:{record_id}:{header_name}: unknown evidence token {token_id}")

    pdf_entries = data["pdf_manifest"]
    pdf_hashes: dict[str, dict[str, Any]] = {}
    for entry in pdf_entries:
        pdf_path = benchmark_input_path(root, entry["relative_path"])
        if not pdf_path.exists():
            errors.append(f"pdf_manifest:{entry.get('pdf_id')}: PDF does not exist: {pdf_path}")
            continue
        actual_hash = sha256_file(pdf_path)
        if actual_hash != entry["sha256"]:
            errors.append(f"pdf_manifest:{entry.get('pdf_id')}: SHA-256 mismatch")
        if pdf_path.stat().st_size != entry["size_bytes"]:
            errors.append(f"pdf_manifest:{entry.get('pdf_id')}: size_bytes mismatch")
        if entry["sha256"] in pdf_hashes:
            errors.append(f"pdf_manifest:{entry.get('pdf_id')}: duplicate PDF SHA-256 entry")
        pdf_hashes[entry["sha256"]] = entry

    dev_hashes: set[str] = set()
    test_hashes: set[str] = set()
    known_pdf_names: set[str] = set()
    for record in complete_registry:
        record_id = record["record_id"]
        if record.get("scope") not in {"CONSOLIDATED", "SEPARATE"}:
            errors.append(f"registry:{record_id}: scope must be CONSOLIDATED or SEPARATE")
        pdf_path = benchmark_input_path(root, record["benchmark_pdf_path"])
        known_pdf_names.add(pdf_path.name)
        if not pdf_path.exists():
            errors.append(f"registry:{record_id}: benchmark PDF is missing")
        elif sha256_file(pdf_path) != record["pdf_sha256"]:
            errors.append(f"registry:{record_id}: PDF SHA-256 mismatch")
        if record["pdf_sha256"] not in pdf_hashes:
            errors.append(f"registry:{record_id}: PDF SHA-256 absent from pdf_manifest")
        if record["dataset_split"] == "dev":
            dev_hashes.add(record["pdf_sha256"])
        elif record["dataset_split"] == "test":
            test_hashes.add(record["pdf_sha256"])
        else:
            errors.append(f"registry:{record_id}: dataset_split must be dev or test")
    if dev_hashes & test_hashes:
        errors.append(f"split: dev and test share PDF hashes: {sorted(dev_hashes & test_hashes)}")

    split_manifest_path = bench / "data/development/source" / "pdf_split_manifest.jsonl"
    if split_manifest_path.exists():
        split_rows = read_jsonl(split_manifest_path)
        split_ids = [item.get("pdf_id") for item in split_rows]
        split_paths = [item.get("relative_path") for item in split_rows]
        split_hashes = [item.get("sha256") for item in split_rows]
        for field, values in (
            ("pdf_id", split_ids),
            ("relative_path", split_paths),
            ("sha256", split_hashes),
        ):
            if duplicates(values):
                errors.append(f"pdf_split_manifest: duplicate {field}: {duplicates(values)}")
        split_counts = Counter(item.get("dataset_split") for item in split_rows)
        if split_counts != Counter({"test": 16, "dev": 4}):
            errors.append(
                f"pdf_split_manifest: expected dev=4/test=16, found {dict(split_counts)}"
            )
        split_company_sets: dict[str, set[str]] = {"dev": set(), "test": set()}
        for item in split_rows:
            pdf_id = item.get("pdf_id", "UNKNOWN")
            if item.get("schema_version") != "independent_pdf_split_v1":
                errors.append(f"pdf_split_manifest:{pdf_id}: invalid schema_version")
            if item.get("scope") not in {"CONSOLIDATED", "SEPARATE"}:
                errors.append(f"pdf_split_manifest:{pdf_id}: invalid scope")
            if item.get("split_status") != "LOCKED_PRE_CHUNKING":
                errors.append(f"pdf_split_manifest:{pdf_id}: split is not locked")
            split = item.get("dataset_split")
            if split in split_company_sets:
                split_company_sets[split].add(str(item.get("company")))
            pdf_path = benchmark_input_path(root, str(item.get("relative_path")))
            if not pdf_path.exists():
                errors.append(f"pdf_split_manifest:{pdf_id}: PDF is missing: {pdf_path}")
            elif sha256_file(pdf_path) != item.get("sha256"):
                errors.append(f"pdf_split_manifest:{pdf_id}: SHA-256 mismatch")
        overlap = split_company_sets["dev"] & split_company_sets["test"]
        if overlap:
            errors.append(
                f"pdf_split_manifest: dev/test company overlap: {sorted(overlap)}"
            )
        split_summary = manifest.get("independent_pdf_split", {})
        expected_summary = {
            "status": "LOCKED_PRE_CHUNKING",
            "pdf_count": len(split_rows),
            "dev_pdf_count": split_counts.get("dev", 0),
            "test_pdf_count": split_counts.get("test", 0),
            "companies": {
                "dev": sorted(split_company_sets["dev"]),
                "test": sorted(split_company_sets["test"]),
            },
        }
        if split_summary != expected_summary:
            errors.append(
                f"manifest: independent_pdf_split={split_summary!r}, expected {expected_summary!r}"
            )

    for label in ("stage1", "stage2"):
        for record in data[label]:
            record_id = record.get("record_id", "UNKNOWN")
            for kind, path, value in walk_keys_and_strings(record):
                if kind == "key" and value in FORBIDDEN_QWEN_KEYS:
                    errors.append(f"{label}:{record_id}:{json_path(path)}: forbidden Qwen field")
                if kind == "string":
                    if value in known_pdf_names or value.lower().endswith(".pdf"):
                        errors.append(f"{label}:{record_id}:{json_path(path)}: PDF identity leaked")
                    if re.search(r"(?:^|[/\\])data[/\\](?:pdf|gold|output)(?:[/\\]|$)", value, re.I):
                        errors.append(f"{label}:{record_id}:{json_path(path)}: source path leaked")
            common = input_by_id.get(record_id)
            if not common:
                errors.append(f"{label}:{record_id}: record_id absent from common input")
                continue
            for shared_field in ("benchmark_status", "candidate_anchor", "source_evidence"):
                if record.get(shared_field) != common.get(shared_field):
                    errors.append(f"{label}:{record_id}:{shared_field}: differs from common input")

    stage1_ids = [record.get("record_id") for record in data["stage1"]]
    if duplicates(stage1_ids):
        errors.append(f"stage1: duplicate record_id values: {duplicates(stage1_ids)}")
    if set(stage1_ids) != set(input_by_id):
        errors.append("stage1: record_id set differs from common input")
    stage2_keys = [(record.get("record_id"), record.get("target_value_index")) for record in data["stage2"]]
    if duplicates(stage2_keys):
        errors.append(f"stage2: duplicate record/value keys: {duplicates(stage2_keys)}")
    expected_stage2 = {
        (record_id, value_index)
        for record_id, values in value_by_id.items()
        for value_index in values
    }
    if set(stage2_keys) != expected_stage2:
        errors.append("stage2: record_id/target_value_index coverage differs from common input")

    for label in ("sgstr", "qwen"):
        method_expected = "SG_STR" if label == "sgstr" else "QWEN3_4B_C2"
        prediction_ids = [record.get("record_id") for record in data[label]]
        if duplicates(prediction_ids):
            errors.append(f"{label}: duplicate prediction record_id")
        for record in data[label]:
            record_id = record["record_id"]
            if record_id not in input_by_id:
                errors.append(f"{label}:{record_id}: prediction has no common input")
                continue
            if record["method"] != method_expected:
                errors.append(f"{label}:{record_id}: method must be {method_expected}")
            reconstruction = record["source_reconstruction"]
            mappings = reconstruction["value_period_mappings"]
            if reconstruction["status"] == "COMPLETE":
                mapping_indexes = [mapping["value_index"] for mapping in mappings]
                if set(mapping_indexes) != set(value_by_id[record_id]) or duplicates(mapping_indexes):
                    errors.append(f"{label}:{record_id}: COMPLETE output must map every value exactly once")
            for mapping in mappings:
                value_index = mapping["value_index"]
                if value_by_id[record_id].get(value_index) != mapping["raw_value"]:
                    errors.append(f"{label}:{record_id}:value_index={value_index}: raw_value differs from input")
                check_period(mapping["canonical_period"], f"{label}:{record_id}:value_index={value_index}", errors)
                for token_id in mapping["evidence_token_ids"]:
                    if token_id not in evidence_by_id[record_id]:
                        errors.append(f"{label}:{record_id}:value_index={value_index}: unknown evidence token {token_id}")
            if label == "sgstr" and data[label]:
                for required in ("source_localization", "safety_checks", "decision"):
                    if required not in record:
                        errors.append(f"sgstr:{record_id}: missing method-specific field {required}")
            if label == "qwen" and data[label]:
                for required in ("stage1", "stage2", "generation", "sampling", "agreement", "validation"):
                    if required not in record:
                        errors.append(f"qwen:{record_id}: missing method-specific field {required}")

    gold_status_counts = Counter(record["annotation_status"] for record in data["gold"])
    pending_gold = any(
        record["annotation_status"] not in {"HUMAN_APPROVED", "EXCLUDED"}
        for record in data["gold"]
    )
    if gold_status_counts.get("EXCLUDED"):
        warnings.append(
            f"Gold contains {gold_status_counts['EXCLUDED']} predeclared EXCLUDED records; "
            "official metrics must omit them."
        )
    if pending_gold:
        warnings.append("Gold contains unresolved records; official evaluation is not allowed.")
        if manifest.get("official_evaluation_allowed") is not False:
            errors.append("manifest: official_evaluation_allowed must be false while Gold is not complete")
    if manifest.get("gold_status") == "HUMAN_APPROVED" and pending_gold:
        errors.append("manifest: gold_status conflicts with Gold annotations")
    if not test_hashes and manifest.get("official_evaluation_allowed") is not False:
        errors.append("manifest: official evaluation cannot be enabled without an independent test PDF")
    expected_test_ready = (
        bool(test_hashes)
        and not pending_gold
        and len(complete_registry) == len(data["registry"])
    )
    if manifest.get("independent_test_ready") != expected_test_ready:
        errors.append(
            "manifest: independent_test_ready conflicts with test split and Gold status"
        )

    example_files = [path for path in bench.rglob("*") if path.is_file() and "example" in path.name.lower()]
    manifest_hash_paths = set(manifest.get("artifact_sha256", {}))
    for example in example_files:
        relative = example.relative_to(root).as_posix()
        if relative in manifest_hash_paths:
            errors.append(f"manifest: example artifact must not be an official hashed input: {relative}")
    for relative, expected_hash in manifest.get("artifact_sha256", {}).items():
        artifact = benchmark_input_path(root, relative)
        if not artifact.exists():
            errors.append(f"manifest:{relative}: hashed artifact is missing")
        elif sha256_file(artifact) != expected_hash:
            errors.append(f"manifest:{relative}: artifact SHA-256 mismatch")

    counts = manifest.get("counts", {})
    expected_counts = {
        "pdf": len(data["pdf_manifest"]),
        "records_total": len(data["registry"]),
        "records_valid": len(data["input"]),
        "records_incomplete": sum(1 for record in data["registry"] if record.get("source_context_status") != "COMPLETE"),
        "qwen_stage1_records": len(data["stage1"]),
        "qwen_stage2_records": len(data["stage2"]),
    }
    for name, actual in expected_counts.items():
        if counts.get(name) != actual:
            errors.append(f"manifest: counts.{name}={counts.get(name)!r}, expected {actual}")
    expected_scope_counts = dict(
        sorted(Counter(record.get("scope") for record in data["registry"]).items())
    )
    if counts.get("scope_counts") != expected_scope_counts:
        errors.append(
            f"manifest: counts.scope_counts={counts.get('scope_counts')!r}, "
            f"expected {expected_scope_counts}"
        )

    if errors:
        print(f"VALIDATION FAILED ({len(errors)} errors)")
        for error in errors:
            print(f"ERROR: {error}")
        for warning in warnings:
            print(f"WARNING: {warning}")
        return 1

    print("VALIDATION PASSED")
    print(
        f"records={len(data['input'])}; pdf={len(data['pdf_manifest'])}; "
        f"stage1={len(data['stage1'])}; stage2={len(data['stage2'])}; "
        f"sgstr_predictions={len(data['sgstr'])}; qwen_predictions={len(data['qwen'])}"
    )
    for warning in warnings:
        print(f"WARNING: {warning}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
