#!/usr/bin/env python3
"""Synchronize benchmark seeds with the canonical geometry-complete chunks.

This script selects every source-geometry-complete structured table row from
the canonical chunking output.  It does not create Gold labels and does not
read predictions from either SG-STR or Qwen.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Iterable


def project_root() -> Path:
    return Path(__file__).resolve().parents[3]


def benchmark_root() -> Path:
    return Path(__file__).resolve().parents[1]


def read_jsonl(path: Path) -> list[dict[str, Any]]:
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


def main() -> int:
    root = project_root()
    bench = benchmark_root()
    chunks_path = bench / "chunking" / "chunks_clean.jsonl"
    split_manifest_path = bench / "source" / "pdf_split_manifest.jsonl"

    split_by_filename = {
        Path(record["relative_path"]).name: record
        for record in read_jsonl(split_manifest_path)
    }
    eligible = []
    for chunk in read_jsonl(chunks_path):
        context = chunk.get("context", {})
        if (
            chunk.get("chunk_type") == "table_row"
            and context.get("structured_table_validated") is True
            and context.get("localization_status") == "SOURCE_GEOMETRY_COMPLETE"
            and context.get("source_bbox")
            and context.get("values")
            and all(value.get("source_bbox") for value in context["values"])
        ):
            eligible.append(chunk)

    eligible.sort(key=lambda item: item["chunk_id"])
    seeds = []
    for ordinal, chunk in enumerate(eligible, 1):
        source_file = chunk["source_file"]
        split_record = split_by_filename.get(source_file)
        if not split_record:
            raise ValueError(f"No PDF split record for {source_file}")
        split = split_record["dataset_split"]
        document_id = chunk["document_id"]
        page = int(chunk["page"])
        cache_dir = bench / "chunking" / split / "ocr_cache" / document_id
        cache_matches = sorted(cache_dir.glob(f"p{page:04d}_*.json"))
        if len(cache_matches) > 1:
            raise ValueError(f"Multiple page caches for {document_id} page {page}")

        seed = {
            "record_id": f"R{ordinal:06d}",
            "dataset_split": split,
            "scope": split_record["scope"],
            "benchmark_status": (
                "DEVELOPMENT_PENDING_GOLD"
                if split == "dev"
                else "HELD_OUT_TEST_PENDING_GOLD"
            ),
            "chunk_id": chunk["chunk_id"],
            "chunk_source_path": chunks_path.relative_to(root).as_posix(),
            "project_pdf_path": split_record["relative_path"],
            "benchmark_pdf_name": f"{split}/{source_file}",
            "source_page": page,
            "geometry_source": "CANONICAL_CHUNKING",
            "page_geometry_mode": "OCR_CACHE" if cache_matches else "NATIVE_PDF_TEXT",
            "page_geometry_source_path": (
                cache_matches[0].relative_to(root).as_posix() if cache_matches else None
            ),
            "notes": (
                "Automatically selected from the canonical geometry-complete chunking "
                "output; Gold remains pending direct PDF verification."
            ),
        }
        seeds.append(seed)

    write_jsonl(bench / "source" / "record_seeds.jsonl", seeds)
    print(
        f"Synchronized {len(seeds)} seeds from canonical chunks: "
        f"dev={sum(item['dataset_split'] == 'dev' for item in seeds)}, "
        f"test={sum(item['dataset_split'] == 'test' for item in seeds)}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
