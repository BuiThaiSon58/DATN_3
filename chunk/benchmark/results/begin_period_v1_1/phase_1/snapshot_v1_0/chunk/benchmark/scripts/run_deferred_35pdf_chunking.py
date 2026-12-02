#!/usr/bin/env python3
"""Re-run chunking for the deferred 35-PDF audit set, not the active benchmark."""

from __future__ import annotations

import argparse
import hashlib
import json
import logging
import os
import re
import sys
import tempfile
from collections import Counter
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
FORK_ROOT = ROOT / "chunk" / "pipeline_v2"
if str(FORK_ROOT) not in sys.path:
    sys.path.insert(0, str(FORK_ROOT))

from src.chunking.pipeline import PipelineStats, run_pipeline  # noqa: E402
from src.schemas.models import PipelineConfig, document_id_from_path  # noqa: E402


DEFAULT_INPUT = ROOT / "chunk" / "benchmark" / "deferred" / "annotated_35pdf_set_not_in_use"
DEFAULT_OUTPUT = DEFAULT_INPUT / "chunking"
PROTECTED = (
    ROOT / "data" / "output" / "rq1" / "shared" / "v2" / "query_candidates_v2.jsonl",
    ROOT / "data" / "output" / "rq1" / "shared" / "v2" / "query_candidates_v2.lock.json",
    ROOT / "chunk" / "benchmark" / "chunking" / "chunks_clean.jsonl",
    ROOT / "chunk" / "benchmark" / "manifest.json",
)


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def write_json(path: Path, payload: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def protected_hashes() -> dict[str, str]:
    missing = [path for path in PROTECTED if not path.exists()]
    if missing:
        raise FileNotFoundError(f"Protected artifacts missing: {missing}")
    return {path.relative_to(ROOT).as_posix(): sha256(path) for path in PROTECTED}


def period_from_name(stem: str) -> str | None:
    quarter = re.search(r"Q([1-4])_(20\d{2})", stem, re.IGNORECASE)
    if quarter:
        return f"{quarter.group(2)}-Q{quarter.group(1)}"
    half = re.search(r"6T_(20\d{2})", stem, re.IGNORECASE)
    if half:
        return f"{half.group(1)}-H1"
    annual = re.search(
        r"(?:(?:Baocaotaichinh_)?(20\d{2})_Kiemtoan|Kiemtoan_(20\d{2}))",
        stem,
        re.IGNORECASE,
    )
    if annual:
        return annual.group(1) or annual.group(2)
    vietnamese_quarter = re.search(
        r"quy[_\- ]*([1-4])[_\- ]*(?:nam[_\- ]*)?(20\d{2})",
        stem,
        re.IGNORECASE,
    )
    if vietnamese_quarter:
        return f"{vietnamese_quarter.group(2)}-Q{vietnamese_quarter.group(1)}"
    audited = re.search(r"(?:kiem[_\- ]*toan|bctc[_\- ]*kiem[_\- ]*toan)[_\- ]*(20\d{2})", stem, re.IGNORECASE)
    if audited:
        return audited.group(1)
    return None


def build_metadata(pdf_paths: list[Path]) -> list[dict]:
    rows = []
    for path in pdf_paths:
        stem = path.stem
        company_match = re.search(r"___([a-z0-9]+)___", stem, re.IGNORECASE)
        if company_match:
            company = company_match.group(1).upper()
        elif re.match(r"\d+_vtd_", stem, re.IGNORECASE):
            company = "VTD"
        else:
            company = "ABI" if ("abi" in stem.casefold() or stem.startswith("vi_")) else stem.split("_")[0]
        period = period_from_name(stem)
        if period is None:
            raise ValueError(f"Cannot verify reporting period from curated filename: {path.name}")
        if "Hopnhat" in stem:
            scope = "CONSOLIDATED"
        elif "Congtyme" in stem or company == "ABI":
            scope = "SEPARATE"
        else:
            scope = "UNKNOWN"
        rows.append({
            "document_id": document_id_from_path(path),
            "source_file": path.name,
            "company": company,
            "reporting_period": period,
            "scope": scope,
            "report_type": "FINANCIAL_STATEMENT",
            "metadata_status": "VERIFIED",
            "metadata_verification_basis": (
                "PDF_COVER_AND_CURATED_FILENAME" if company == "ABI" else "CURATED_FILENAME"
            ),
        })
    return rows


def stats_dict(stats: PipelineStats) -> dict:
    value = asdict(stats)
    value["statement_types"] = dict(sorted(stats.statement_types.items()))
    value["rejection_reasons"] = dict(sorted(stats.rejection_reasons.items()))
    return value


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input-dir", type=Path, default=DEFAULT_INPUT)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument(
        "--metadata-path",
        type=Path,
        default=None,
        help="Optional metadata destination; defaults to INPUT_DIR/independent_metadata.json",
    )
    args = parser.parse_args()
    input_dir = args.input_dir.resolve()
    output_dir = args.output_dir.resolve()
    if output_dir.exists() and any(output_dir.iterdir()):
        raise FileExistsError(f"Refusing to overwrite non-empty output: {output_dir}")
    pdf_paths = sorted(input_dir.glob("*.pdf"), key=lambda path: path.name.casefold())
    if not pdf_paths:
        raise FileNotFoundError(f"No PDFs in {input_dir}")

    metadata = build_metadata(pdf_paths)
    metadata_path = (
        args.metadata_path.resolve()
        if args.metadata_path is not None
        else input_dir / "independent_metadata.json"
    )
    write_json(metadata_path, metadata)
    before = protected_hashes()
    started = datetime.now(timezone.utc)
    output_dir.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".chunking-staging-", dir=output_dir.parent) as temporary:
        staging = Path(temporary)
        config = PipelineConfig(
            ocr_enabled=True,
            ocr_dpi=250,
            ocr_languages=("vie", "eng"),
            tesseract_cmd=r"C:\Program Files\Tesseract-OCR\tesseract.exe",
            tessdata_dir=ROOT / "data" / "tessdata",
        )
        stats = run_pipeline(input_dir, staging, config, metadata_path)
        after = protected_hashes()
        if after != before:
            raise RuntimeError("Protected RQ1/20-PDF benchmark artifacts changed")
        os.replace(staging, output_dir)

    clean_path = output_dir / "chunks_clean.jsonl"
    clean_rows = [json.loads(line) for line in clean_path.read_text(encoding="utf-8-sig").splitlines() if line]
    chunk_ids = [str(row.get("chunk_id")) for row in clean_rows]
    duplicates = [item for item, count in Counter(chunk_ids).items() if count > 1]
    if duplicates:
        raise RuntimeError(f"Duplicate chunk IDs: {duplicates[:10]}")
    finished = datetime.now(timezone.utc)
    manifest = {
        "schema_version": "independent_folder_chunking_v1",
        "status": "CHUNKING_COMPLETE_NOT_FROZEN",
        "input_dir": input_dir.relative_to(ROOT).as_posix(),
        "output_dir": output_dir.relative_to(ROOT).as_posix(),
        "pdf_count": len(pdf_paths),
        "pdf_sha256": {path.name: sha256(path) for path in pdf_paths},
        "metadata_sha256": sha256(metadata_path),
        "started_at_utc": started.isoformat(),
        "finished_at_utc": finished.isoformat(),
        "runtime_seconds": (finished - started).total_seconds(),
        "config": {
            "ocr_dpi": 250,
            "ocr_languages": ["vie", "eng"],
            "enable_tables": True,
            "schema_source": "chunk/pipeline_v2",
        },
        "stats": stats_dict(stats),
        "clean_chunk_type_counts": dict(Counter(row.get("chunk_type") for row in clean_rows)),
        "duplicate_chunk_ids": duplicates,
        "output_sha256": {
            path.relative_to(output_dir).as_posix(): sha256(path)
            for path in sorted(output_dir.rglob("*")) if path.is_file()
        },
        "protected_hashes_before": before,
        "protected_hashes_after": after,
        "protected_unchanged": before == after,
        "bm25_run": False,
    }
    write_json(output_dir / "manifest.json", manifest)
    print(json.dumps(manifest, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    raise SystemExit(main())
