"""Build a method-blind RQ2 source-eligibility adjudication worklist.

This script reads only the frozen RQ2 annotation inputs listed below. It does
not import or open ranking, baseline, reconciliation, or method-output
artifacts. Gold source eligibility is not inferred here: every decision field
is emitted as null for source-first human adjudication.
"""

from __future__ import annotations

import hashlib
import json
from collections import Counter
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[4]
SUPPORT = ROOT / "data" / "gold" / "rq2" / "support_annotation"
OUT = Path(__file__).resolve().parent

PAIR_PATH = SUPPORT / "pair_support_review.jsonl"
WORKLIST_PATH = SUPPORT / "blinded_worklist.jsonl"
POOL_PATH = ROOT / "data" / "output" / "rq1" / "shared" / "v2" / "query_candidates_v2.jsonl"
LOCK_PATH = ROOT / "data" / "output" / "rq1" / "shared" / "v2" / "query_candidates_v2.lock.json"

EXPECTED_POOL_SHA256 = "0560bb6ff6efc7e7a1c4450e49284a9d93cb1fc9c1f14d1d7fe541ad2351f678"
EXPECTED_LOCK_SHA256 = "68e4731663c4bb80f0c582a9312914ec70ee489f5f114991b734daafd4714d2a"

FORBIDDEN_TOKENS = (
    "sg-str",
    "sgstr",
    "b1_ocr",
    "b2_table",
    "reconcile",
    "abstain",
    "effective_full",
    "method_output",
)


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    with path.open("r", encoding="utf-8") as handle:
        for line_number, line in enumerate(handle, 1):
            if not line.strip():
                continue
            value = json.loads(line)
            if not isinstance(value, dict):
                raise ValueError(f"{path}:{line_number}: record must be an object")
            rows.append(value)
    return rows


def blind_sort_key(row: dict[str, Any]) -> str:
    identity = f"{row['query_id']}|{row['unit_id']}|{row['chunk_id']}"
    return hashlib.sha256(identity.encode("utf-8")).hexdigest()


def build() -> tuple[list[dict[str, Any]], dict[str, Any]]:
    pool_hash = sha256(POOL_PATH)
    lock_hash = sha256(LOCK_PATH)
    if pool_hash != EXPECTED_POOL_SHA256 or lock_hash != EXPECTED_LOCK_SHA256:
        raise ValueError("frozen pool or lock hash differs from the approved benchmark")

    pair_rows = read_jsonl(PAIR_PATH)
    source_rows = read_jsonl(WORKLIST_PATH)
    source_by_key = {
        (row["query_id"], row["required_unit"]["unit_id"], row["chunk_id"]): row
        for row in source_rows
    }
    if len(source_by_key) != len(source_rows):
        raise ValueError("blinded_worklist contains duplicate query/unit/chunk keys")

    partial_rows = [row for row in pair_rows if row.get("proposed_label") == "PARTIAL"]
    worklist: list[dict[str, Any]] = []
    for pair in partial_rows:
        key = (pair["query_id"], pair["unit_id"], pair["chunk_id"])
        source = source_by_key.get(key)
        if source is None:
            raise ValueError(f"missing frozen candidate for {key}")
        worklist.append(
            {
                "blind_id": hashlib.sha256("|".join(key).encode("utf-8")).hexdigest()[:16],
                "query_id": source["query_id"],
                "unit_id": source["required_unit"]["unit_id"],
                "display_id": source["display_id"],
                "chunk_id": source["chunk_id"],
                "required_unit": source["required_unit"],
                "candidate": {
                    "chunk_type": source["chunk_type"],
                    "text": source["text"],
                    "source_file": source["source_file"],
                    "source_location": source["source_location"],
                    "context": source["context"],
                    "document_metadata": source["document_metadata"],
                },
                "representation_label": "PARTIAL",
                "representation_reason": pair.get("support_reason"),
                "adjudication": {
                    "source_row_and_value_match": None,
                    "missing_information_type": None,
                    "pdf_mapping_unique": None,
                    "source_eligible": None,
                    "source_derived_value_period_mapping": None,
                    "ineligible_reason": None,
                    "pdf_page_checked": None,
                    "adjudicator_note": None,
                },
            }
        )

    worklist.sort(key=blind_sort_key)
    serialized = "\n".join(json.dumps(row, ensure_ascii=False) for row in worklist) + "\n"
    lowered = serialized.lower()
    leaked = [token for token in FORBIDDEN_TOKENS if token in lowered]
    if leaked:
        raise ValueError(f"method-related tokens leaked into blind worklist: {leaked}")

    output_path = OUT / "blind_source_worklist.jsonl"
    output_path.write_text(serialized, encoding="utf-8")
    manifest = {
        "protocol": "RQ2_SOURCE_ELIGIBILITY_BLIND_V1",
        "scope_rule": "ALL_AND_ONLY_HUMAN_PARTIAL_PAIRS",
        "record_count": len(worklist),
        "unique_query_unit_count": len({(r["query_id"], r["unit_id"]) for r in worklist}),
        "unique_chunk_count": len({r["chunk_id"] for r in worklist}),
        "chunk_type_counts": dict(Counter(r["candidate"]["chunk_type"] for r in worklist)),
        "decision_counts": {"UNADJUDICATED": len(worklist)},
        "method_outputs_accessed": False,
        "method_predictions_embedded": False,
        "ranking_features_accessed": False,
        "input_sha256": {
            str(PAIR_PATH.relative_to(ROOT)).replace("\\", "/"): sha256(PAIR_PATH),
            str(WORKLIST_PATH.relative_to(ROOT)).replace("\\", "/"): sha256(WORKLIST_PATH),
            str(POOL_PATH.relative_to(ROOT)).replace("\\", "/"): pool_hash,
            str(LOCK_PATH.relative_to(ROOT)).replace("\\", "/"): lock_hash,
        },
        "output_sha256": sha256(output_path),
        "forbidden_method_tokens_checked": list(FORBIDDEN_TOKENS),
        "annotation_status": "NOT_STARTED",
        "official_gold_ready": False,
    }
    (OUT / "blind_source_manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return worklist, manifest


if __name__ == "__main__":
    rows, metadata = build()
    print(json.dumps({"records": len(rows), **metadata}, ensure_ascii=False, indent=2))
