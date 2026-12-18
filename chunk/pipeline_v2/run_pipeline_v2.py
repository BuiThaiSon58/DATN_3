#!/usr/bin/env python3
"""Run the geometry-complete chunker fork on the independent RQ1c benchmark.

The geometry-aware parser shares common modules with the research corpus parser.
The runner never writes to data/chunks, the frozen candidate pool, or the
project metadata catalog.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import logging
import os
import shutil
import sys
import tempfile
from collections import Counter
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

FORK_ROOT = Path(__file__).resolve().parent
ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.geometry.chunking.pipeline import PipelineStats, run_pipeline  # noqa: E402
from src.schemas.models import PipelineConfig  # noqa: E402


BENCH = ROOT / "chunk" / "benchmark"
sys.path.insert(0, str(BENCH / "scripts"))

from _input_paths import benchmark_input_path  # noqa: E402

PDF_ROOT = BENCH / "data/development/pdf"
CHUNKING_ROOT = BENCH / "data/development/chunks"
SPLIT_MANIFEST = BENCH / "data/development/source" / "pdf_split_manifest.jsonl"
METADATA = BENCH / "data/development/source" / "chunking_metadata.json"
PROTECTED = (
    ROOT / "config.py",
    ROOT / "data" / "metadata" / "documents.json",
    ROOT / "data" / "chunks" / "chunks.jsonl",
    ROOT / "data" / "output" / "rq1" / "shared" / "v2" / "query_candidates_v2.jsonl",
    ROOT / "data" / "output" / "rq1" / "shared" / "v2" / "query_candidates_v2.lock.json",
)
OLD_SOURCE_DIRS = (
    ROOT / "src" / "chunking",
    ROOT / "src" / "parsing",
    ROOT / "src" / "schemas",
    ROOT / "src" / "utils",
)
LOCKED_OLD_SOURCE_TREE_SHA256 = "e3afa262bcc2b501025a20da753d7ecd4a87c9cb814c17b86d5aba78cc5734fd"


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def source_tree_sha256(paths: tuple[Path, ...]) -> str:
    """Hash relative path + content hash for a deterministic source snapshot."""
    entries: list[str] = []
    for directory in paths:
        for path in sorted(directory.rglob("*.py"), key=lambda item: item.as_posix()):
            if "__pycache__" in path.parts:
                continue
            entries.append(f"{path.relative_to(ROOT).as_posix()}={sha256(path)}")
    return hashlib.sha256("\n".join(entries).encode("utf-8")).hexdigest()


def fork_source_sha256() -> str:
    return source_tree_sha256((ROOT / "src/geometry", *OLD_SOURCE_DIRS))


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8-sig").splitlines() if line.strip()]


def write_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\n") as handle:
        json.dump(payload, handle, ensure_ascii=False, indent=2)
        handle.write("\n")


def protected_hashes() -> dict[str, str]:
    missing = [path for path in PROTECTED if not path.exists()]
    if missing:
        raise FileNotFoundError(f"Protected pipeline artifact missing: {missing}")
    values = {path.relative_to(ROOT).as_posix(): sha256(path) for path in PROTECTED}
    old_source = source_tree_sha256(OLD_SOURCE_DIRS)
    if old_source != LOCKED_OLD_SOURCE_TREE_SHA256:
        raise RuntimeError(
            "Locked old source tree differs from the pre-fork snapshot: "
            f"expected={LOCKED_OLD_SOURCE_TREE_SHA256}, actual={old_source}"
        )
    values["OLD_SOURCE_TREE_SHA256"] = old_source
    return values


def stats_to_dict(stats: PipelineStats) -> dict[str, Any]:
    payload = asdict(stats)
    payload["statement_types"] = dict(sorted(stats.statement_types.items()))
    payload["rejection_reasons"] = dict(sorted(stats.rejection_reasons.items()))
    return payload


def validate_split_inputs(split: str) -> list[dict[str, Any]]:
    rows = [row for row in read_jsonl(SPLIT_MANIFEST) if row["dataset_split"] == split]
    expected = 4 if split == "dev" else 16
    if len(rows) != expected:
        raise ValueError(f"{split}: expected {expected} PDFs, found {len(rows)}")
    for row in rows:
        path = benchmark_input_path(ROOT, row["relative_path"])
        if not path.exists():
            raise FileNotFoundError(path)
        if sha256(path) != row["sha256"]:
            raise ValueError(f"{row['pdf_id']}: PDF SHA-256 mismatch")
        expected_parent = (PDF_ROOT / split).resolve()
        if path.resolve().parent != expected_parent:
            raise ValueError(f"{row['pdf_id']}: PDF is outside pdf/{split}")
    return rows


def pipeline_config() -> PipelineConfig:
    tesseract = Path(r"C:\Program Files\Tesseract-OCR\tesseract.exe")
    tessdata = ROOT / "data" / "tessdata"
    if not tesseract.exists():
        raise FileNotFoundError(tesseract)
    for language in ("vie", "eng"):
        if not (tessdata / f"{language}.traineddata").exists():
            raise FileNotFoundError(tessdata / f"{language}.traineddata")
    return PipelineConfig(
        ocr_enabled=True,
        ocr_dpi=250,
        ocr_languages=("vie", "eng"),
        tesseract_cmd=str(tesseract),
        tessdata_dir=str(tessdata),
    )


def run_split(split: str, chunking_root: Path, cache_root: Path) -> None:
    rows = validate_split_inputs(split)
    before_path = chunking_root / "protected_hashes_before.json"
    before = protected_hashes()
    if before_path.exists():
        recorded = json.loads(before_path.read_text(encoding="utf-8-sig"))
        if recorded != before:
            raise RuntimeError("Protected pipeline inputs changed since the benchmark run began")
    else:
        write_json(before_path, before)

    final_dir = chunking_root / split
    if final_dir.exists():
        raise FileExistsError(
            f"Refusing to overwrite completed split: {final_dir}. "
            "Create a new version if a full rerun is required."
        )
    chunking_root.mkdir(parents=True, exist_ok=True)
    started = datetime.now(timezone.utc)
    with tempfile.TemporaryDirectory(prefix=f".{split}-staging-", dir=chunking_root) as temporary:
        staging = Path(temporary)
        legacy_cache = cache_root / split / "ocr_cache"
        if legacy_cache.exists():
            shutil.copytree(legacy_cache, staging / "ocr_cache", dirs_exist_ok=True)
        stats = run_pipeline(
            PDF_ROOT / split,
            staging,
            pipeline_config(),
            METADATA,
        )
        after = protected_hashes()
        if after != before:
            raise RuntimeError("Existing pipeline artifacts changed during isolated chunking")
        os.replace(staging, final_dir)
    finished = datetime.now(timezone.utc)
    run_manifest = {
        "schema_version": "geometry_complete_chunking_run_v2",
        "fork_source_sha256": fork_source_sha256(),
        "old_source_tree_sha256": LOCKED_OLD_SOURCE_TREE_SHA256,
        "reused_legacy_ocr_cache": legacy_cache.exists(),
        "split": split,
        "started_at_utc": started.isoformat(),
        "finished_at_utc": finished.isoformat(),
        "duration_seconds": (finished - started).total_seconds(),
        "input_pdf_count": len(rows),
        "input_pdf_sha256": {row["relative_path"]: row["sha256"] for row in rows},
        "metadata_path": METADATA.relative_to(ROOT).as_posix(),
        "metadata_sha256": sha256(METADATA),
        "config": {
            "ocr_dpi": 250,
            "ocr_languages": ["vie", "eng"],
            "tesseract_oem": 3,
            "tesseract_psm": 6,
            "enable_tables": True,
        },
        "stats": stats_to_dict(stats),
        "output_sha256": {
            path.relative_to(final_dir).as_posix(): sha256(path)
            for path in sorted(final_dir.rglob("*")) if path.is_file()
        },
        "protected_hashes_before": before,
        "protected_hashes_after": after,
        "protected_unchanged": before == after,
    }
    write_json(final_dir / "run_manifest.json", run_manifest)
    print(json.dumps({"status": "COMPLETE", "split": split, "stats": run_manifest["stats"]}, ensure_ascii=False))


def combine_outputs(chunking_root: Path) -> None:
    split_dirs = [chunking_root / "dev", chunking_root / "test"]
    if any(not path.exists() for path in split_dirs):
        raise FileNotFoundError("Both chunking/dev and chunking/test must exist before finalization")
    before = json.loads((chunking_root / "protected_hashes_before.json").read_text(encoding="utf-8-sig"))
    after = protected_hashes()
    if before != after:
        raise RuntimeError("Protected pipeline artifacts changed; refusing to finalize")
    aggregate_names = (
        "chunks_raw.jsonl",
        "chunks_clean.jsonl",
        "rejected_chunks.jsonl",
        "processing_errors.jsonl",
        "page_processing.jsonl",
    )
    aggregate_hashes: dict[str, str] = {}
    aggregate_counts: dict[str, int] = {}
    for name in aggregate_names:
        destination = chunking_root / name
        with destination.open("w", encoding="utf-8", newline="\n") as output:
            count = 0
            for split_dir in split_dirs:
                source = split_dir / name
                with source.open("r", encoding="utf-8-sig") as handle:
                    for line in handle:
                        if line.strip():
                            output.write(line.rstrip("\r\n") + "\n")
                            count += 1
        aggregate_counts[name] = count
        aggregate_hashes[name] = sha256(destination)

    chunks = read_jsonl(chunking_root / "chunks_clean.jsonl")
    chunk_ids = [row.get("chunk_id") for row in chunks]
    duplicate_ids = sorted(item for item, count in Counter(chunk_ids).items() if count > 1)
    if duplicate_ids:
        raise RuntimeError(f"Duplicate chunk IDs in aggregate: {duplicate_ids[:10]}")
    source_files = {row.get("source_file") for row in chunks}
    expected_files = {row["relative_path"].split("/")[-1] for row in read_jsonl(SPLIT_MANIFEST)}
    if source_files != expected_files:
        raise RuntimeError(
            f"Aggregate source files differ from split manifest: "
            f"missing={sorted(expected_files-source_files)}, extra={sorted(source_files-expected_files)}"
        )
    structured = [
        row for row in chunks
        if row.get("chunk_type") == "table_row"
        and (row.get("context") or {}).get("structured_table_validated") is True
    ]
    incomplete_geometry: list[str] = []
    geometry_sources: Counter[str] = Counter()
    for row in structured:
        context = row.get("context") or {}
        values = context.get("values") or []
        if (
            not context.get("source_bbox")
            or not values
            or any(
                not value.get("source_bbox")
                or value.get("source_column_ordinal") is None
                for value in values
            )
        ):
            incomplete_geometry.append(str(row.get("chunk_id")))
        geometry_sources[str(row.get("text_source") or "unknown")] += 1
    if incomplete_geometry:
        raise RuntimeError(
            "Structured rows missing value-level geometry: "
            f"{incomplete_geometry[:10]}"
        )
    manifest = {
        "schema_version": "geometry_complete_chunking_final_v2",
        "finalized_at_utc": datetime.now(timezone.utc).isoformat(),
        "split_manifests": {
            split: json.loads((chunking_root / split / "run_manifest.json").read_text(encoding="utf-8-sig"))
            for split in ("dev", "test")
        },
        "aggregate_counts": aggregate_counts,
        "aggregate_sha256": aggregate_hashes,
        "clean_chunk_type_counts": dict(sorted(Counter(row.get("chunk_type") for row in chunks).items())),
        "clean_document_count": len(source_files),
        "duplicate_chunk_ids": duplicate_ids,
        "structured_table_rows": len(structured),
        "structured_rows_by_geometry_source": dict(sorted(geometry_sources.items())),
        "structured_rows_missing_value_geometry": len(incomplete_geometry),
        "fork_source_sha256": fork_source_sha256(),
        "old_source_tree_sha256": LOCKED_OLD_SOURCE_TREE_SHA256,
        "protected_hashes_before": before,
        "protected_hashes_after": after,
        "protected_unchanged": before == after,
        "old_pipeline_modified": False,
        "bm25_run": False,
    }
    write_json(chunking_root / "chunking_manifest.json", manifest)
    print(json.dumps({"status": "FINALIZED", **manifest["aggregate_counts"], "chunk_types": manifest["clean_chunk_type_counts"]}, ensure_ascii=False))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--split", choices=("dev", "test"))
    parser.add_argument("--finalize", action="store_true")
    parser.add_argument("--output-root", type=Path, default=CHUNKING_ROOT)
    parser.add_argument("--cache-root", type=Path, default=CHUNKING_ROOT)
    args = parser.parse_args()
    if bool(args.split) == bool(args.finalize):
        parser.error("Choose exactly one of --split or --finalize")
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    if args.finalize:
        combine_outputs(args.output_root)
    else:
        run_split(args.split, args.output_root, args.cache_root)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
