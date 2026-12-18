"""Resolve asset paths recorded before the benchmark directory migration."""

import json
from functools import lru_cache
from pathlib import Path


BENCHMARK = Path(__file__).resolve().parents[1] / "chunk/benchmark"


@lru_cache(maxsize=1)
def _result_aliases():
    index = BENCHMARK / "results/artifact_paths.json"
    return json.loads(index.read_text(encoding="utf-8")) if index.is_file() else {}


def result_input_path(path: Path) -> Path:
    if path.exists():
        return path
    absolute = path.resolve()
    if absolute.is_relative_to(BENCHMARK):
        target = _result_aliases().get(absolute.relative_to(BENCHMARK).as_posix())
        if target:
            return BENCHMARK / target
    return path


def benchmark_input_path(repository: Path, recorded: str) -> Path:
    return result_input_path(_migrated_input_path(repository, recorded))


def _migrated_input_path(repository: Path, recorded: str) -> Path:
    path = Path(recorded)
    if path.is_absolute():
        return path

    prefix = Path("chunk/benchmark")
    if not path.is_relative_to(prefix):
        return repository / path

    relative = path.relative_to(prefix)
    data = repository / prefix / "data"
    for previous, current in (
        ("chunking", "development/chunks"),
        ("source", "development/source"),
        ("deferred/annotated_35pdf_set_not_in_use/chunking", "adaptation/chunks"),
    ):
        if relative.is_relative_to(previous):
            return data / current / relative.relative_to(previous)
    if relative.parent == Path("evaluation/sgstr_freeze_20261125") and relative.name in {
        "freeze_manifest.json", "SGSTR_FREEZE_REPORT.md", "sgstr_source.tar.gz",
    }:
        return repository / prefix / "releases/pre_refactor" / relative.name
    if relative.is_relative_to("evaluation/sgstr_comparison"):
        return repository / prefix / "results/development/sgstr_comparison" / relative.relative_to("evaluation/sgstr_comparison")
    deferred = Path("deferred/annotated_35pdf_set_not_in_use")
    if relative.is_relative_to(deferred):
        legacy = relative.relative_to(deferred)
        current = data / "adaptation"
        if legacy.suffix.lower() == ".pdf" and len(legacy.parts) == 1:
            return current / "pdf" / legacy
        if legacy == Path("value_period_gold.jsonl"):
            return current / "gold" / legacy
        if legacy == Path("NEEDS_REVIEW_BY_PDF.jsonl"):
            return current / "annotation" / legacy
        if legacy == Path("independent_metadata.json"):
            return current / legacy
        if len(legacy.parts) >= 3 and legacy.parts[:2] in (("adaptation", "dev"), ("adaptation", "test")):
            split, tail = legacy.parts[1], Path(*legacy.parts[2:])
            if tail.name in {"pdf_manifest.jsonl", "chunks_clean.jsonl", "value_period_gold.jsonl"} and len(tail.parts) == 1:
                return current / "splits" / split / tail
            return repository / prefix / "results/adaptation" / split / tail
        if legacy == Path("adaptation/split_manifest.json"):
            return current / "splits/split_manifest.json"
        if legacy.name.startswith(("STAGE_A_", "STAGE_B_", "STAGE_C_")):
            return repository / prefix / "archive/development_stages" / legacy.name
        return repository / prefix / "archive/adaptation_history" / legacy.relative_to("adaptation")
    if relative.is_relative_to("evaluation/sgstr_accuracy_supplement_20261125"):
        tail = relative.relative_to("evaluation/sgstr_accuracy_supplement_20261125")
        if tail.parts and tail.parts[0] in {"dev_abc", "test_abc", "test_semantic_replay"}:
            split = tail.parts[0].split("_", 1)[0]
            return repository / prefix / "results/adaptation" / split / tail
        return repository / prefix / "results/development/sgstr_accuracy_supplement_20261125" / tail
    if relative.is_relative_to("pdf"):
        return data / "development/pdf" / relative.relative_to("pdf")
    if relative.is_relative_to("prompts"):
        return repository / prefix / "configs" / relative
    if relative == Path("sealed/value_period_gold.jsonl"):
        return data / "development/gold" / relative.name
    if relative == Path("sealed/extracted_provenance.jsonl"):
        return data / "development/extracted" / relative.name
    if not relative.is_relative_to("final data"):
        return repository / path

    final = data / "final_test"
    relative = relative.relative_to("final data")
    if relative.is_relative_to("gold/chunking"):
        return final / "chunks" / relative.relative_to("gold/chunking")
    if relative == Path("gold/independent_metadata.json"):
        return final / relative.name
    if relative.is_relative_to("gold") and relative.name.startswith("NEEDS_REVIEW_"):
        return final / "annotation" / relative.relative_to("gold")
    if relative.suffix.lower() == ".pdf":
        return final / "pdf" / relative
    return final / relative
