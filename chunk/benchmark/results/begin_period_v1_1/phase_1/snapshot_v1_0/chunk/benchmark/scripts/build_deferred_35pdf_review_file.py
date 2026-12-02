"""Extract unresolved records from the deferred 35-PDF set for review.

Every non-empty output line has exactly the same record schema as
``value_period_gold.jsonl``. Records are ordered by PDF, page and chunk ID. A
single blank line separates adjacent PDF groups.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from copy import deepcopy
from collections import Counter
from pathlib import Path
from typing import Any, Iterable

import adjudicate_deferred_35pdf_gold_from_pdf as pdf_gold


ROOT = Path(__file__).resolve().parents[3]
BASE = ROOT / "chunk" / "benchmark" / "deferred" / "annotated_35pdf_set_not_in_use"
GOLD_PATH = BASE / "value_period_gold.jsonl"
CHUNK_PATH = BASE / "chunking" / "chunks_clean.jsonl"
OCR_CACHE = BASE / "chunking" / "ocr_cache"
OUTPUT_PATH = BASE / "NEEDS_REVIEW_BY_PDF.jsonl"


def read_jsonl(path: Path) -> Iterable[dict[str, Any]]:
    with path.open("r", encoding="utf-8") as handle:
        for line_number, line in enumerate(handle, start=1):
            if not line.strip():
                continue
            try:
                yield json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(f"Invalid JSONL at {path}:{line_number}: {exc}") from exc


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def header_object(
    raw_text: Any,
    bbox: Any,
    words: list[dict[str, Any]],
    page: int,
) -> dict[str, Any] | None:
    if isinstance(raw_text, dict):
        raw_text = raw_text.get("raw_text")
    repaired = pdf_gold.repair_mojibake(raw_text)
    if not repaired:
        return None
    normalized_bbox = pdf_gold.bbox_dict(bbox)
    token_ids = (
        pdf_gold.header_evidence(words, normalized_bbox, page)
        if normalized_bbox is not None
        else []
    )
    return {
        "raw_text": repaired,
        "bbox": normalized_bbox,
        "evidence_token_ids": token_ids,
    }


def mapping_templates(
    chunk: dict[str, Any],
    words: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    page = int(chunk.get("page") or 0)
    values = ((chunk.get("context") or {}).get("values") or [])
    mappings: list[dict[str, Any]] = []
    for value_index, value in enumerate(values):
        ordinal = value.get("source_column_ordinal")
        if ordinal is not None:
            ordinal = int(ordinal)
        mappings.append(
            {
                "value_index": value_index,
                "source_value": str(value.get("raw_value") or ""),
                "source_value_bbox": pdf_gold.bbox_dict(value.get("source_bbox")),
                "source_column_ordinal": ordinal,
                "parent_header": header_object(
                    value.get("parent_header"),
                    value.get("parent_header_bbox"),
                    words,
                    page,
                ),
                "child_header": header_object(
                    value.get("raw_temporal_header"),
                    value.get("child_header_bbox"),
                    words,
                    page,
                ),
                "canonical_period": {
                    "type": None,
                    "date": None,
                    "start": None,
                    "end": None,
                },
                "resolution_basis": None,
            }
        )
    return mappings


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--gold", type=Path, default=GOLD_PATH)
    parser.add_argument("--chunks", type=Path, default=CHUNK_PATH)
    parser.add_argument("--ocr-cache", type=Path, default=OCR_CACHE)
    parser.add_argument("--pdf-dir", type=Path, default=BASE)
    parser.add_argument("--output", type=Path, default=OUTPUT_PATH)
    args = parser.parse_args()
    source_records = [
        record
        for record in read_jsonl(args.gold)
        if record.get("annotation_status") == "NEEDS_REVIEW"
    ]
    target_ids = {record["chunk_id"] for record in source_records}
    chunks = {
        chunk["chunk_id"]: chunk
        for chunk in read_jsonl(args.chunks)
        if chunk.get("chunk_id") in target_ids
    }
    missing_chunks = sorted(target_ids - set(chunks))
    if missing_chunks:
        raise ValueError(f"Missing source chunks; first IDs: {missing_chunks[:5]}")

    word_cache: dict[tuple[str, int], list[dict[str, Any]]] = {}
    records: list[dict[str, Any]] = []
    for source_record in source_records:
        record = deepcopy(source_record)
        chunk = chunks[record["chunk_id"]]
        page = int(record.get("source_page") or 0)
        cache_key = (record["document_id"], page)
        if cache_key not in word_cache:
            cache_path = pdf_gold.find_cache(args.ocr_cache, record["document_id"], page)
            words = pdf_gold.load_words(cache_path)
            if not words:
                words = list(pdf_gold.load_native_pdf_words(
                    str((args.pdf_dir / str(record.get("source_file") or "")).resolve()),
                    page,
                ))
            word_cache[cache_key] = words
        record["gold_value_period_mappings"] = mapping_templates(
            chunk, word_cache[cache_key]
        )
        records.append(record)

    records.sort(
        key=lambda record: (
            str(record.get("source_file", "")).casefold(),
            int(record.get("source_page", -1)),
            str(record.get("chunk_id", "")),
        )
    )

    chunk_ids = [record.get("chunk_id") for record in records]
    if len(chunk_ids) != len(set(chunk_ids)):
        raise ValueError("Duplicate chunk_id among NEEDS_REVIEW records")
    if any(not record.get("source_file") for record in records):
        raise ValueError("A NEEDS_REVIEW record is missing source_file")

    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", encoding="utf-8", newline="\n") as handle:
        previous_pdf: str | None = None
        for record in records:
            source_file = record["source_file"]
            if previous_pdf is not None and source_file != previous_pdf:
                handle.write("\n")
            handle.write(json.dumps(record, ensure_ascii=False, separators=(",", ":")))
            handle.write("\n")
            previous_pdf = source_file

    pdf_counts = Counter(record["source_file"] for record in records)
    empty_templates = sum(not record["gold_value_period_mappings"] for record in records)
    template_mappings = sum(
        len(record["gold_value_period_mappings"]) for record in records
    )
    unique_pages = {
        (record["source_file"], record.get("source_page")) for record in records
    }
    print(
        json.dumps(
            {
                "output": str(args.output),
                "records": len(records),
                "pdf_groups": len(pdf_counts),
                "blank_group_separators": max(0, len(pdf_counts) - 1),
                "pages": len(unique_pages),
                "mapping_templates": template_mappings,
                "records_without_structured_values": empty_templates,
                "sha256": sha256(args.output),
            },
            ensure_ascii=False,
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
