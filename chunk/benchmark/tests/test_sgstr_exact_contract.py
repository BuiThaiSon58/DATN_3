from __future__ import annotations

import importlib.util
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[3]
COMMON_PATH = ROOT / "chunk" / "benchmark" / "scripts" / "sgstr_exact" / "common.py"


def load_common():
    spec = importlib.util.spec_from_file_location("sgstr_exact_common_test", COMMON_PATH)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def read_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8-sig").splitlines() if line.strip()]


def test_registered_population_has_rq1c_candidate_contract():
    common = load_common()
    benchmark = ROOT / "chunk" / "benchmark"
    registry = read_jsonl(benchmark / "data/development/source" / "benchmark_records.jsonl")
    manifest = json.loads((benchmark / "manifest.json").read_text(encoding="utf-8"))
    chunks = {
        row["chunk_id"]: row
        for row in read_jsonl(benchmark / "data/development/chunks" / "chunks_clean.jsonl")
        if row.get("chunk_type") == "table_row"
    }
    assert len(registry) == manifest["benchmark_records"]
    assert set(row["chunk_id"] for row in registry) <= set(chunks)
    for row in registry:
        candidate = common.adapt_chunk(chunks[row["chunk_id"]])
        assert common.eligibility_errors(candidate) == []
        assert candidate["source_location"]["page"] == chunks[row["chunk_id"]]["page"]
        assert candidate["source_location"]["bbox"] == chunks[row["chunk_id"]]["context"]["source_bbox"]
        assert candidate["context"]["values"] == chunks[row["chunk_id"]]["context"]["values"]
        assert candidate["context"]["evidence_periods"] == chunks[row["chunk_id"]]["context"]["evidence_periods"]


def test_unregistered_rows_are_not_silently_promoted():
    benchmark = ROOT / "chunk" / "benchmark"
    manifest = json.loads((benchmark / "manifest.json").read_text(encoding="utf-8"))
    registry_ids = {row["chunk_id"] for row in read_jsonl(benchmark / "data/development/source" / "benchmark_records.jsonl")}
    table_rows = [
        row
        for row in read_jsonl(benchmark / "data/development/chunks" / "chunks_clean.jsonl")
        if row.get("chunk_type") == "table_row" and row["chunk_id"] not in registry_ids
    ]
    assert len(table_rows) == manifest["chunk_counts"]["table_row"] - manifest["benchmark_records"]
    assert not (set(row["chunk_id"] for row in table_rows) & registry_ids)


def test_exact_runner_imports_original_rq1c_functions():
    common = load_common()
    rq1c = common.load_rq1c()
    assert Path(rq1c.__file__).resolve() == common.LEGACY_RUNNER.resolve()
    for name in ("locate_source_row", "align_header_value_period", "make_final_decision", "self_check_constraints"):
        assert callable(getattr(rq1c, name))
