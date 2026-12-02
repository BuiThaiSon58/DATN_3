"""Load the frozen RQ1c implementation without copying its algorithm."""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path
from types import ModuleType


ROOT = Path(__file__).resolve().parents[4]
LEGACY_RUNNER = ROOT / "data" / "gold" / "rq1" / "rq1c_audit" / "experiment" / "run_rq1c.py"


def load_rq1c() -> ModuleType:
    spec = importlib.util.spec_from_file_location("rq1c_exact_legacy", LEGACY_RUNNER)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load {LEGACY_RUNNER}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def read_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8-sig").splitlines() if line.strip()]


def adapt_chunk(chunk: dict) -> dict:
    """Map the new chunk paths to the exact candidate contract used by RQ1c."""
    context = dict(chunk.get("context") or {})
    return {
        "chunk_id": chunk.get("chunk_id"),
        "document_id": chunk.get("document_id"),
        "source_file": chunk.get("source_file"),
        "source_location": {
            "page": chunk.get("page"),
            "bbox": context.get("source_bbox"),
        },
        "chunk_type": chunk.get("chunk_type"),
        "text": chunk.get("text"),
        "context": context,
        "document_metadata": chunk.get("document_metadata") or {},
    }


def eligibility_errors(candidate: dict) -> list[str]:
    context = candidate.get("context") or {}
    errors = []
    if candidate.get("chunk_type") != "table_row":
        errors.append("NOT_TABLE_ROW")
    if not candidate.get("source_file"):
        errors.append("MISSING_SOURCE_FILE")
    location = candidate.get("source_location") or {}
    if location.get("page") is None:
        errors.append("MISSING_SOURCE_PAGE")
    if not location.get("bbox"):
        errors.append("MISSING_SOURCE_BBOX")
    values = context.get("values") or []
    if not values:
        errors.append("MISSING_STRUCTURED_VALUES")
    elif any(value.get("raw_value") in (None, "") for value in values):
        errors.append("MISSING_RAW_VALUE")
    if not context.get("evidence_periods"):
        errors.append("MISSING_EXTRACTED_EVIDENCE_PERIODS")
    return errors
