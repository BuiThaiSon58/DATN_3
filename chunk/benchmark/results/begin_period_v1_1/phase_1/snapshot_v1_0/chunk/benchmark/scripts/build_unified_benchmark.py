#!/usr/bin/env python3
"""Build the single independent benchmark after a clean 20-PDF rerun.

The builder preserves the core record/Gold schemas, deduplicates the
PDF-verified relative-page pass against the corpus-wide pass, and migrates
only records whose source chunk is present in the new run.  Legacy records
not emitted by the new detector are recorded as exclusions; they are never
treated as negative examples.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
from collections import Counter
from pathlib import Path


ROOT = Path(__file__).resolve().parents[3]
BENCH = ROOT / "chunk" / "benchmark"


def read_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8-sig").splitlines() if line.strip()]


def write_jsonl(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        "".join(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n" for row in rows),
        encoding="utf-8",
    )


def write_json(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def core_gold_shape(row: dict) -> dict:
    mappings = []
    for item in row["gold_value_period_mappings"]:
        mappings.append({
            "value_index": item["value_index"],
            "source_column_ordinal": item["source_column_ordinal"],
            "parent_header": _header_shape(item.get("parent_header")),
            "child_header": _header_shape(item.get("child_header")),
            "canonical_period": item["canonical_period"],
        })
    provenance = row["annotation_provenance"]
    notes = str(provenance.get("notes") or "")
    extra = [
        f"source_file={provenance.get('source_file')}" if provenance.get("source_file") else "",
        f"source_page={provenance.get('source_page')}" if provenance.get("source_page") else "",
        str(provenance.get("source_policy_basis") or ""),
    ]
    notes = "; ".join(part for part in [notes, *extra] if part)
    shaped_provenance = {
        "annotator": provenance.get("annotator"),
        "verified_against_pdf": bool(provenance.get("verified_against_pdf")),
        "notes": notes,
    }
    if provenance.get("verification_date"):
        shaped_provenance["verification_date"] = provenance["verification_date"]
    return {
        "schema_version": "value_period_gold_v1",
        "record_id": row["record_id"],
        "annotation_status": row["annotation_status"],
        "gold_value_period_mappings": mappings,
        "annotation_provenance": shaped_provenance,
    }


def _header_shape(header: dict | None) -> dict | None:
    if header is None:
        return None
    output = {
        "raw_text": header["raw_text"],
        "evidence_token_ids": list(header.get("evidence_token_ids") or []),
    }
    if header.get("bbox"):
        output["bbox"] = header["bbox"]
    return output


def initial_period(value: dict) -> dict:
    period = value.get("period")
    if isinstance(period, dict) and period.get("type") in {"POINT_IN_TIME", "RANGE", "YEAR", "UNKNOWN"}:
        return period
    return {
        "type": "UNKNOWN",
        "label": "UNKNOWN",
        "raw_text": value.get("raw_temporal_header"),
        "source": "RQ1A_EXPLICIT_ONLY",
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--staging-root", type=Path, required=True)
    parser.add_argument("--output-root", type=Path, required=True)
    args = parser.parse_args()

    chunking = args.staging_root / "chunking"
    reparse = args.staging_root / "relative_reparse"
    output = args.output_root
    if output.exists():
        raise FileExistsError(output)

    base_clean = read_jsonl(chunking / "chunks_clean.jsonl")
    base_raw = read_jsonl(chunking / "chunks_raw.jsonl")
    relative_rows = read_jsonl(reparse / "reparsed_table_chunks.jsonl")
    clean_by_id = {row["chunk_id"]: row for row in base_clean}
    raw_by_id = {row["chunk_id"]: row for row in base_raw}
    overlapping_relative = 0
    for row in relative_rows:
        if row["chunk_id"] in clean_by_id:
            overlapping_relative += 1
            continue
        clean_by_id[row["chunk_id"]] = row
        raw_by_id[row["chunk_id"]] = row
    clean_rows = sorted(clean_by_id.values(), key=lambda row: row["chunk_id"])
    raw_rows = sorted(raw_by_id.values(), key=lambda row: row["chunk_id"])

    shutil.copytree(chunking, output / "chunking")
    write_jsonl(output / "chunking" / "chunks_clean.jsonl", clean_rows)
    write_jsonl(output / "chunking" / "chunks_raw.jsonl", raw_rows)

    old_registry = read_jsonl(BENCH / "source" / "benchmark_records.jsonl")
    old_gold = {row["record_id"]: row for row in read_jsonl(BENCH / "sealed" / "value_period_gold.jsonl")}
    old_extracted = {
        row["record_id"]: row for row in read_jsonl(BENCH / "sealed" / "extracted_provenance.jsonl")
    }
    split_rows = read_jsonl(BENCH / "source" / "pdf_split_manifest.jsonl")
    split_by_document = {Path(row["relative_path"]).stem: row for row in split_rows}

    registry: list[dict] = []
    gold: list[dict] = []
    extracted: list[dict] = []
    exclusions: list[dict] = []
    retained_core_ids: set[str] = set()
    for row in old_registry:
        if row["chunk_id"] not in clean_by_id:
            exclusions.append({
                "record_id": row["record_id"],
                "chunk_id": row["chunk_id"],
                "reason": "NOT_EMITTED_BY_CLEAN_RERUN",
                "metric_policy": "EXCLUDE_NOT_NEGATIVE",
            })
            continue
        retained_core_ids.add(row["record_id"])
        migrated = dict(row)
        migrated["chunk_source_path"] = "chunk/benchmark/chunking/chunks_clean.jsonl"
        migrated["benchmark_status"] = "UNIFIED_BENCHMARK_PDF_VERIFIED_GOLD"
        migrated["benchmark_stratum"] = "CORE_RERUN"
        migrated["notes"] = "Migrated from core population after clean rerun; source chunk ID reproduced."
        registry.append(migrated)
        gold.append(core_gold_shape(old_gold[row["record_id"]]))
        extracted.append(old_extracted[row["record_id"]])

    relative_gold = read_jsonl(BENCH / "annotation" / "relative_header_value_period_gold.jsonl")
    for gold_row in relative_gold:
        chunk_id = gold_row["chunk_id"]
        if chunk_id not in clean_by_id:
            raise RuntimeError(f"Relative Gold chunk absent from unified chunks: {chunk_id}")
        chunk = clean_by_id[chunk_id]
        split = split_by_document[chunk["document_id"]]
        registry.append({
            "record_id": gold_row["record_id"],
            "chunk_id": chunk_id,
            "chunk_source_path": "chunk/benchmark/chunking/chunks_clean.jsonl",
            "benchmark_pdf_path": split["relative_path"],
            "pdf_sha256": split["sha256"],
            "source_page": chunk["page"],
            "page_geometry_path": None,
            "page_geometry_sha256": None,
            "source_context_status": "COMPLETE",
            "dataset_split": split["dataset_split"],
            "scope": (chunk.get("document_metadata") or {}).get("scope"),
            "benchmark_status": "UNIFIED_BENCHMARK_PDF_VERIFIED_GOLD",
            "benchmark_stratum": "RELATIVE_HEADER",
            "notes": "Relative-header stratum; Gold created from PDF without SG-STR/C2 predictions.",
        })
        gold.append(core_gold_shape(gold_row))
        values = (chunk.get("context") or {}).get("values") or []
        extracted.append({
            "schema_version": "extracted_provenance_v1",
            "record_id": gold_row["record_id"],
            "initial_value_period_mappings": [
                {"value_index": index, "initial_period": initial_period(value)}
                for index, value in enumerate(values)
            ],
        })

    registry.sort(key=lambda row: row["record_id"])
    gold.sort(key=lambda row: row["record_id"])
    extracted.sort(key=lambda row: row["record_id"])
    if not (len(registry) == len(gold) == len(extracted)):
        raise RuntimeError("Unified registry/Gold/extracted counts differ")
    if len({row["record_id"] for row in registry}) != len(registry):
        raise RuntimeError("Duplicate unified record IDs")
    if len({row["chunk_id"] for row in registry}) != len(registry):
        raise RuntimeError("Duplicate unified benchmark chunk IDs")

    write_jsonl(output / "source" / "benchmark_records.jsonl", registry)
    write_jsonl(output / "source" / "excluded_legacy_gold_records.jsonl", exclusions)
    write_jsonl(output / "sealed" / "value_period_gold.jsonl", gold)
    write_jsonl(output / "sealed" / "extracted_provenance.jsonl", extracted)
    shutil.copy2(BENCH / "source" / "pdf_split_manifest.jsonl", output / "source" / "pdf_split_manifest.jsonl")
    shutil.copy2(BENCH / "source" / "pdf_manifest.jsonl", output / "source" / "pdf_manifest.jsonl")
    shutil.copy2(BENCH / "source" / "chunking_metadata.json", output / "source" / "chunking_metadata.json")
    shutil.copytree(BENCH / "source" / "page_geometry", output / "source" / "page_geometry")
    shutil.copy2(
        BENCH / "audit_temporal_headers" / "page_table_verification.jsonl",
        output / "source" / "verified_relative_pages.jsonl",
    )

    manifest = {
        "schema_version": "rq1c_independent_unified_benchmark_v1",
        "status": "UNIFIED_BENCHMARK_BUILT_NOT_FROZEN",
        "pdf_count": len(split_rows),
        "chunk_counts": dict(Counter(row.get("chunk_type") for row in clean_rows)),
        "clean_chunks": len(clean_rows),
        "benchmark_records": len(registry),
        "human_approved_gold_records": sum(row["annotation_status"] == "HUMAN_APPROVED" for row in gold),
        "retained_core_records": len(retained_core_ids),
        "relative_header_records": len(relative_gold),
        "legacy_core_records_excluded_after_rerun": len(exclusions),
        "relative_rows_reproduced_by_corpus_pass": overlapping_relative,
        "relative_rows_added_from_pdf_verified_page_pass": len(relative_rows) - overlapping_relative,
        "temporal_extraction_policy": "RQ1A_EXPLICIT_ONLY_UNKNOWN_FOR_UNRESOLVED_RELATIVE_HEADERS",
        "schema_policy": "CORE_POPULATION_SCHEMAS_PRESERVED",
        "excluded_record_policy": "NOT_EMITTED_ROWS_ARE_EXCLUDED_NOT_NEGATIVE",
        "gold_prediction_leakage": False,
        "bm25_run": False,
        "hashes": {},
    }
    tracked = [
        output / "chunking" / "chunks_clean.jsonl",
        output / "source" / "benchmark_records.jsonl",
        output / "source" / "excluded_legacy_gold_records.jsonl",
        output / "sealed" / "value_period_gold.jsonl",
        output / "sealed" / "extracted_provenance.jsonl",
        output / "source" / "verified_relative_pages.jsonl",
    ]
    manifest["hashes"] = {
        path.relative_to(output).as_posix(): sha256(path) for path in tracked
    }
    write_json(output / "manifest.json", manifest)
    print(json.dumps(manifest, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
