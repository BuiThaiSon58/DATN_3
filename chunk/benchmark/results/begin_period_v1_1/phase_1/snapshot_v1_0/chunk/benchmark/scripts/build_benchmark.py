#!/usr/bin/env python3
"""Build the source-grounded temporal recovery benchmark artifacts.

This builder consumes an internal seed registry. It copies immutable PDFs, uses
raw OCR plus sanitized E1 geometry, creates anonymized model input, and keeps
initial extracted provenance in a sealed file. It never creates Gold labels.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable

from pypdf import PdfReader


BUILDER_VERSION = "1.0.0"
SCHEMA_VERSIONS = {
    "temporal_recovery_input": "temporal_recovery_input_v1",
    "extracted_provenance": "extracted_provenance_v1",
    "value_period_gold": "value_period_gold_v1",
    "temporal_recovery_output": "temporal_recovery_output_v1",
}


def project_root() -> Path:
    return Path(__file__).resolve().parents[3]


def benchmark_root() -> Path:
    return Path(__file__).resolve().parents[1]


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


def write_jsonl(path: Path, records: Iterable[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\n") as handle:
        for record in records:
            handle.write(json.dumps(record, ensure_ascii=False, separators=(",", ":")))
            handle.write("\n")


def write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\n") as handle:
        json.dump(payload, handle, ensure_ascii=False, indent=2)
        handle.write("\n")


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def bbox_from_word(word: dict[str, Any]) -> dict[str, int]:
    left = int(word["left"])
    top = int(word["top"])
    return {
        "left": left,
        "top": top,
        "right": left + int(word["width"]),
        "bottom": top + int(word["height"]),
    }


def bbox_from_ltrb(value: dict[str, Any]) -> dict[str, int]:
    return {
        "left": int(value["left"]),
        "top": int(value["top"]),
        "right": int(value["right"]),
        "bottom": int(value["bottom"]),
    }


def native_page_geometry(pdf_path: Path, page_number: int, dpi: int = 250) -> dict[str, Any]:
    import pymupdf as fitz

    scale = dpi / 72.0
    with fitz.open(pdf_path) as document:
        page = document[page_number - 1]
        page_rect = page.rect
        rotation_matrix = page.rotation_matrix
        words = []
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
            words.append(
                {
                    "text": text,
                    "confidence": 100.0,
                    "left": left,
                    "top": top,
                    "width": right - left,
                    "height": bottom - top,
                    "block_num": int(block_num),
                    "par_num": 0,
                    "line_num": int(line_num),
                    "word_num": int(word_num),
                    "low_confidence": False,
                }
            )
        return {
            "width": max(1, int(round(page_rect.width * scale))),
            "height": max(1, int(round(page_rect.height * scale))),
            "geometry_source": "native",
            "words": words,
        }


def load_page_geometry(seed: dict[str, Any], root: Path, pdf_path: Path) -> dict[str, Any]:
    source_path = seed.get("page_geometry_source_path")
    if source_path:
        payload = json.loads((root / source_path).read_text(encoding="utf-8-sig"))
        return {
            "width": int(payload["width"]),
            "height": int(payload["height"]),
            "geometry_source": "ocr",
            "words": payload.get("words", []),
        }
    return native_page_geometry(pdf_path, int(seed["source_page"]))


def intersects(a: dict[str, int], b: dict[str, int]) -> bool:
    return not (
        a["right"] <= b["left"]
        or a["left"] >= b["right"]
        or a["bottom"] <= b["top"]
        or a["top"] >= b["bottom"]
    )


def group_ocr_lines(
    words: list[dict[str, Any]], evidence_window: dict[str, int]
) -> list[dict[str, Any]]:
    grouped: dict[tuple[int, int, int], list[dict[str, Any]]] = defaultdict(list)
    for word in words:
        if not str(word.get("text", "")).strip():
            continue
        word_box = bbox_from_word(word)
        if intersects(word_box, evidence_window):
            key = (
                int(word.get("block_num", 0)),
                int(word.get("par_num", 0)),
                int(word.get("line_num", 0)),
            )
            grouped[key].append({**word, "_bbox": word_box})

    sorted_groups = sorted(
        grouped.values(),
        key=lambda items: (
            min(item["_bbox"]["top"] for item in items),
            min(item["_bbox"]["left"] for item in items),
        ),
    )
    lines: list[dict[str, Any]] = []
    for line_number, items in enumerate(sorted_groups, 1):
        items.sort(key=lambda item: (item["_bbox"]["left"], item.get("word_num", 0)))
        line_id = f"L{line_number:03d}"
        raw_words = []
        for token_number, item in enumerate(items, 1):
            raw_words.append(
                {
                    "token_id": f"{line_id}_T{token_number:03d}",
                    "text": str(item["text"]),
                    "bbox": item["_bbox"],
                }
            )
        line_bbox = {
            "left": min(token["bbox"]["left"] for token in raw_words),
            "top": min(token["bbox"]["top"] for token in raw_words),
            "right": max(token["bbox"]["right"] for token in raw_words),
            "bottom": max(token["bbox"]["bottom"] for token in raw_words),
        }
        lines.append(
            {
                "evidence_id": line_id,
                "text": " ".join(token["text"] for token in raw_words),
                "bbox": line_bbox,
                "raw_words": raw_words,
            }
        )
    return lines


def find_record(path: Path, key: str, value: str) -> dict[str, Any]:
    matches = [record for record in read_jsonl(path) if record.get(key) == value]
    if len(matches) != 1:
        raise ValueError(f"{path}: expected exactly one {key}={value!r}, found {len(matches)}")
    return matches[0]


def normalize_initial_period(period: dict[str, Any]) -> dict[str, Any]:
    allowed = ("type", "label", "date", "start", "end", "raw_text", "role", "source")
    return {key: period[key] for key in allowed if period.get(key) is not None}


def build_record(seed: dict[str, Any], root: Path, bench: Path) -> tuple[dict[str, Any], ...]:
    record_id = seed["record_id"]
    if seed.get("scope") not in {"CONSOLIDATED", "SEPARATE"}:
        raise ValueError(
            f"{record_id}: scope must be CONSOLIDATED or SEPARATE; "
            "use SEPARATE for a single legal entity or an entity without subsidiaries"
        )
    chunk_path = root / seed["chunk_source_path"]
    source_pdf = root / seed["project_pdf_path"]
    for required_path in (chunk_path, source_pdf):
        if not required_path.exists():
            raise FileNotFoundError(f"{record_id}: missing source artifact: {required_path}")

    chunk = find_record(chunk_path, "chunk_id", seed["chunk_id"])
    if chunk.get("chunk_type") != "table_row":
        raise ValueError(f"{record_id}: chunk_type must be table_row")
    if int(chunk.get("page", -1)) != int(seed["source_page"]):
        raise ValueError(f"{record_id}: seed page and chunk page differ")

    source_hash = sha256_file(source_pdf)
    destination_pdf = bench / "pdf" / seed["benchmark_pdf_name"]
    destination_pdf.parent.mkdir(parents=True, exist_ok=True)
    if destination_pdf.exists():
        if sha256_file(destination_pdf) != source_hash:
            raise ValueError(f"{record_id}: destination PDF exists with a different SHA-256")
    else:
        shutil.copy2(source_pdf, destination_pdf)
    copied_hash = sha256_file(destination_pdf)
    page_count = len(PdfReader(str(destination_pdf)).pages)
    if int(seed["source_page"]) > page_count:
        raise ValueError(f"{record_id}: source_page exceeds PDF page count")

    candidate_values = chunk.get("context", {}).get("values", [])
    if seed.get("geometry_source") == "CANONICAL_CHUNKING":
        context = chunk.get("context", {})
        if context.get("localization_status") != "SOURCE_GEOMETRY_COMPLETE":
            raise ValueError(f"{record_id}: canonical chunk source geometry is incomplete")
        row_bbox = bbox_from_ltrb(context["source_bbox"])
        ordered_values = []
        for value_index, candidate_value in enumerate(candidate_values):
            source_box = candidate_value.get("source_bbox")
            if not source_box:
                raise ValueError(f"{record_id}: value_index={value_index}: source bbox is missing")
            ordered_values.append(
                {
                    "value_index": value_index,
                    "raw_value": str(candidate_value.get("raw_value", "")),
                    "source_bbox": bbox_from_ltrb(source_box),
                }
            )
        page_geometry = load_page_geometry(seed, root, source_pdf)
        page_width = int(page_geometry["width"])
        page_height = int(page_geometry["height"])
        source_words = page_geometry.get("words", [])
        table_bbox = row_bbox
        localization_mode = "CANONICAL_CHUNK_GEOMETRY"
    else:
        ocr_path = root / seed["ocr_cache_path"]
        e1_path = root / seed["e1_source_path"]
        for required_path in (ocr_path, e1_path):
            if not required_path.exists():
                raise FileNotFoundError(f"{record_id}: missing source artifact: {required_path}")
        e1_wrapper = find_record(e1_path, "chunk_id", seed["chunk_id"])
        e1 = e1_wrapper.get("e1", {})
        if e1.get("status") != "PASS" or not e1.get("selected"):
            raise ValueError(f"{record_id}: sanitized E1 geometry is unavailable")
        selected = e1["selected"]
        table_bbox = e1.get("table_region", {}).get("bbox")
        ocr = json.loads(ocr_path.read_text(encoding="utf-8-sig"))
        page_width = int(ocr["width"])
        page_height = int(ocr["height"])
        source_words = ocr.get("words", [])
        source_values = selected.get("source_values", [])
        source_value_boxes = selected.get("source_value_bboxes", [])
        if not (len(candidate_values) == len(source_values) == len(source_value_boxes)):
            raise ValueError(f"{record_id}: value count differs between chunk and E1 geometry")
        ordered_values = [
            {
                "value_index": value_index,
                "raw_value": str(candidate_value.get("raw_value", "")),
                "source_bbox": bbox_from_word(source_box),
            }
            for value_index, (candidate_value, source_box) in enumerate(
                zip(candidate_values, source_value_boxes, strict=True)
            )
        ]
        row_bbox = selected["source_row_bbox"]
        localization_mode = "SHARED_E1_CONDITIONAL"

    # Native PDF dimensions and source boxes may differ by one pixel after
    # independent rounding.  Declare the smallest canvas that contains the
    # actual source geometry; never clip row, value, or source-word boxes.
    right_edges = [row_bbox["right"], *(item["source_bbox"]["right"] for item in ordered_values)]
    bottom_edges = [row_bbox["bottom"], *(item["source_bbox"]["bottom"] for item in ordered_values)]
    right_edges.extend(
        int(word["left"]) + int(word["width"])
        for word in source_words
        if all(key in word for key in ("left", "width"))
    )
    bottom_edges.extend(
        int(word["top"]) + int(word["height"])
        for word in source_words
        if all(key in word for key in ("top", "height"))
    )
    page_width = max(page_width, *right_edges)
    page_height = max(page_height, *bottom_edges)

    # Canonical benchmark records retain the raw page prefix above the target
    # row.  This neutral crop guarantees that long tables still expose their
    # source headers without consuming parser period labels or E2 assignments.
    # Legacy smoke inputs keep the historical fixed-margin behavior.
    header_context_margin_pixels = 350
    context_top = (
        0
        if seed.get("geometry_source") == "CANONICAL_CHUNKING"
        else max(
            0,
            min(int(table_bbox["top"]), int(row_bbox["top"]))
            - header_context_margin_pixels,
        )
    )
    evidence_window = {
        "left": max(0, int(table_bbox["left"])),
        "top": context_top,
        "right": min(page_width, int(table_bbox["right"])),
        "bottom": min(page_height, int(row_bbox["bottom"]) + 1),
    }
    ocr_lines = group_ocr_lines(source_words, evidence_window)
    if not ocr_lines:
        raise ValueError(f"{record_id}: OCR evidence window contains no tokens")
    # OCR engines can assign one logical line to words that slightly cross the
    # crop boundary. Store the union so every emitted line bbox is explicitly
    # contained by the declared evidence window.
    evidence_window = {
        "left": min(evidence_window["left"], *(line["bbox"]["left"] for line in ocr_lines)),
        "top": min(evidence_window["top"], *(line["bbox"]["top"] for line in ocr_lines)),
        "right": max(evidence_window["right"], *(line["bbox"]["right"] for line in ocr_lines)),
        "bottom": max(evidence_window["bottom"], *(line["bbox"]["bottom"] for line in ocr_lines)),
    }

    common_input = {
        "schema_version": SCHEMA_VERSIONS["temporal_recovery_input"],
        "record_id": record_id,
        "task": "VERIFY_AND_RECOVER_VALUE_PERIODS",
        "benchmark_status": seed["benchmark_status"],
        "candidate_anchor": {
            "row_label": chunk["context"]["row_label"],
            "row_code": chunk["context"].get("code"),
            "raw_unit": chunk["context"].get("raw_unit"),
            "row_bbox": row_bbox,
            "ordered_values": ordered_values,
        },
        "source_evidence": {
            "localization_mode": localization_mode,
            "page": {
                "width": page_width,
                "height": page_height,
                "coordinate_system": "RENDER_PIXELS_TOP_LEFT_ORIGIN",
            },
            "evidence_window_bbox": evidence_window,
            "ocr_lines": ocr_lines,
        },
        "recovery_constraints": {
            "map_every_value_exactly_once": True,
            "require_unique_numeric_column": True,
            "require_source_evidence_ids": True,
            "allowed_period_types": ["POINT_IN_TIME", "RANGE"],
            "allow_abstain": True,
            "do_not_use_query_period": True,
        },
    }

    initial_mappings = []
    for value_index, value in enumerate(candidate_values):
        period = value.get("period")
        if not period:
            raise ValueError(f"{record_id}: value_index={value_index}: missing extracted period")
        initial_mappings.append(
            {
                "value_index": value_index,
                "initial_period": normalize_initial_period(period),
            }
        )
    extracted = {
        "schema_version": SCHEMA_VERSIONS["extracted_provenance"],
        "record_id": record_id,
        "initial_value_period_mappings": initial_mappings,
    }
    gold_template = {
        "schema_version": SCHEMA_VERSIONS["value_period_gold"],
        "record_id": record_id,
        "annotation_status": "PENDING_VERIFICATION",
        "gold_value_period_mappings": [],
        "annotation_provenance": {
            "annotator": None,
            "verified_against_pdf": False,
            "notes": "Development template only; no label was inferred from extracted provenance or method output.",
        },
    }

    page_geometry_copy = (
        bench
        / "source"
        / "page_geometry"
        / chunk["document_id"]
        / f"p{int(seed['source_page']):04d}_{seed.get('page_geometry_mode', 'LEGACY').lower()}.json"
    )
    if not page_geometry_copy.exists():
        write_json(
            page_geometry_copy,
            {
                "width": page_width,
                "height": page_height,
                "geometry_source": seed.get("page_geometry_mode", "LEGACY"),
                "words": source_words,
            },
        )

    registry = {
        "record_id": record_id,
        "chunk_id": seed["chunk_id"],
        "chunk_source_path": seed["chunk_source_path"],
        "benchmark_pdf_path": destination_pdf.relative_to(root).as_posix(),
        "pdf_sha256": copied_hash,
        "source_page": int(seed["source_page"]),
        "page_geometry_path": page_geometry_copy.relative_to(root).as_posix(),
        "page_geometry_sha256": sha256_file(page_geometry_copy),
        "source_context_status": "COMPLETE",
        "dataset_split": seed["dataset_split"],
        "scope": seed["scope"],
        "benchmark_status": seed["benchmark_status"],
        "notes": seed.get("notes"),
    }
    pdf_manifest = {
        "pdf_id": Path(seed["benchmark_pdf_name"]).stem,
        "relative_path": destination_pdf.relative_to(root).as_posix(),
        "sha256": copied_hash,
        "size_bytes": destination_pdf.stat().st_size,
        "page_count": page_count,
        "dataset_splits": [seed["dataset_split"]],
    }
    return common_input, extracted, gold_template, registry, pdf_manifest


def artifact_hashes(bench: Path, root: Path) -> dict[str, str]:
    names = [
        "source/record_seeds.jsonl",
        "source/benchmark_records.jsonl",
        "source/pdf_manifest.jsonl",
        "source/pdf_split_manifest.jsonl",
        "inputs/temporal_recovery_input.jsonl",
        "inputs/qwen_stage1_input.jsonl",
        "inputs/qwen_stage2_input.jsonl",
        "sealed/extracted_provenance.jsonl",
        "sealed/value_period_gold.jsonl",
        "predictions/sgstr_output.jsonl",
        "predictions/qwen3_4b_output.jsonl",
    ]
    result: dict[str, str] = {}
    for name in names:
        path = bench / name
        if path.exists():
            result[path.relative_to(root).as_posix()] = sha256_file(path)
    for pattern in (
        "pdf/dev/*.pdf",
        "pdf/test/*.pdf",
        "source/page_geometry/**/*.json",
        "schemas/*.json",
        "scripts/*.py",
    ):
        for path in sorted(bench.glob(pattern)):
            result[path.relative_to(root).as_posix()] = sha256_file(path)
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--seeds",
        type=Path,
        default=benchmark_root() / "source" / "record_seeds.jsonl",
        help="Internal JSONL seed registry.",
    )
    args = parser.parse_args()
    root = project_root()
    bench = benchmark_root()
    for relative in ("pdf", "source/page_geometry", "inputs", "sealed", "predictions", "logs"):
        (bench / relative).mkdir(parents=True, exist_ok=True)

    seeds = read_jsonl(args.seeds)
    seed_ids = [seed["record_id"] for seed in seeds]
    if len(seed_ids) != len(set(seed_ids)):
        raise ValueError("record_seeds.jsonl contains duplicate record_id values")

    inputs: list[dict[str, Any]] = []
    extracted: list[dict[str, Any]] = []
    gold: list[dict[str, Any]] = []
    registry: list[dict[str, Any]] = []
    pdf_by_hash: dict[str, dict[str, Any]] = {}
    errors: list[dict[str, str]] = []
    for seed in seeds:
        try:
            built = build_record(seed, root, bench)
            common, initial, pending_gold, registered, pdf_record = built
            inputs.append(common)
            extracted.append(initial)
            gold.append(pending_gold)
            registry.append(registered)
            pdf_by_hash.setdefault(pdf_record["sha256"], pdf_record)
        except Exception as exc:  # retain explicit failure instead of silently dropping it
            errors.append({"record_id": seed.get("record_id", "UNKNOWN"), "error": str(exc)})
            registry.append(
                {
                    "record_id": seed.get("record_id", "UNKNOWN"),
                    "chunk_id": seed.get("chunk_id"),
                    "source_context_status": "INCOMPLETE",
                    "dataset_split": seed.get("dataset_split"),
                    "scope": seed.get("scope"),
                    "benchmark_status": seed.get("benchmark_status"),
                    "failure_reason": str(exc),
                }
            )

    write_jsonl(bench / "source" / "benchmark_records.jsonl", registry)
    write_jsonl(bench / "source" / "pdf_manifest.jsonl", pdf_by_hash.values())
    write_jsonl(bench / "inputs" / "temporal_recovery_input.jsonl", inputs)
    write_jsonl(bench / "sealed" / "extracted_provenance.jsonl", extracted)
    gold_path = bench / "sealed" / "value_period_gold.jsonl"
    if gold_path.exists():
        existing_gold = {item["record_id"]: item for item in read_jsonl(gold_path)}
        unexpected_ids = set(existing_gold) - {item["record_id"] for item in gold}
        if unexpected_ids:
            raise ValueError(
                "Existing Gold contains record IDs absent from current seeds: "
                f"{sorted(unexpected_ids)}. Refusing to discard annotations."
            )
        gold = [existing_gold.get(item["record_id"], item) for item in gold]
    write_jsonl(gold_path, gold)
    for prediction_name in ("sgstr_output.jsonl", "qwen3_4b_output.jsonl"):
        prediction_path = bench / "predictions" / prediction_name
        if not prediction_path.exists():
            prediction_path.touch()
    write_jsonl(bench / "logs" / "build_errors.jsonl", errors)

    complete_count = len(inputs)
    gold_complete = bool(gold) and all(
        item.get("annotation_status") == "HUMAN_APPROVED" for item in gold
    )
    test_record_count = sum(1 for item in registry if item.get("dataset_split") == "test")
    scope_counts = Counter(
        item.get("scope") for item in registry if item.get("scope") in {"CONSOLIDATED", "SEPARATE"}
    )
    independent_test_ready = bool(test_record_count) and gold_complete and not errors
    split_manifest_path = bench / "source" / "pdf_split_manifest.jsonl"
    split_rows = read_jsonl(split_manifest_path) if split_manifest_path.exists() else []
    split_counts = Counter(item.get("dataset_split") for item in split_rows)
    split_companies = {
        split: sorted({str(item.get("company")) for item in split_rows if item.get("dataset_split") == split})
        for split in ("dev", "test")
    }
    manifest = {
        "benchmark_name": "RQ1c Independent Temporal Recovery Benchmark",
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "schema_versions": SCHEMA_VERSIONS,
        "builder_version": BUILDER_VERSION,
        "pdf_extraction": {
            "source": "EXISTING_RAW_OCR_CACHE",
            "geometry": "SANITIZED_SHARED_E1_CONDITIONAL",
            "coordinate_system": "RENDER_PIXELS_TOP_LEFT_ORIGIN",
            "header_context_strategy": "PAGE_TOP_TO_TARGET_ROW",
            "legacy_header_context_margin_pixels": 350,
            "ocr_configuration": "dpi250_vie-eng_oem3_psm6_g1a1or2c5m0.1rp4d0t0",
        },
        "counts": {
            "pdf": len(pdf_by_hash),
            "records_total": len(seeds),
            "records_valid": complete_count,
            "records_incomplete": len(errors),
            "dev_records": sum(1 for item in registry if item.get("dataset_split") == "dev"),
            "test_records": test_record_count,
            "scope_counts": dict(sorted(scope_counts.items())),
        },
        "gold_status": "HUMAN_APPROVED" if gold_complete else "PENDING_VERIFICATION",
        "independent_test_ready": independent_test_ready,
        "official_evaluation_allowed": independent_test_ready,
        "benchmark_state": "DEVELOPMENT_UNFROZEN",
        "freeze_status": "NOT_FROZEN_PENDING_GOLD_AND_MANUAL_QA",
        "hash_semantics": "INTEGRITY_SNAPSHOT_NOT_A_FREEZE_LOCK",
        "development_notice": (
            "All canonical structured rows are synchronized. Gold remains pending direct "
            "PDF verification; official evaluation is disabled."
        ),
        "independent_pdf_split": {
            "status": "LOCKED_PRE_CHUNKING" if split_rows else "NOT_CREATED",
            "pdf_count": len(split_rows),
            "dev_pdf_count": split_counts.get("dev", 0),
            "test_pdf_count": split_counts.get("test", 0),
            "companies": split_companies,
        },
        "chunking_output": {
            "status": "CANONICAL",
            "path": "chunk/benchmark/chunking/chunks_clean.jsonl",
            "records_selected": len(seeds),
            "sha256": sha256_file(bench / "chunking" / "chunks_clean.jsonl"),
        },
        "artifact_sha256": {},
    }
    write_json(bench / "manifest.json", manifest)
    manifest["artifact_sha256"] = artifact_hashes(bench, root)
    write_json(bench / "manifest.json", manifest)

    print(
        f"Built {complete_count}/{len(seeds)} records; "
        f"incomplete={len(errors)}; gold={manifest['gold_status']}."
    )
    if errors:
        print(f"See {(bench / 'logs' / 'build_errors.jsonl').relative_to(root)}")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
