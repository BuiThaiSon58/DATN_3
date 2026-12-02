"""Verify that relocated benchmark paths match frozen inputs."""

import hashlib
import json
from pathlib import Path

from _experiment import BENCHMARK
from _input_paths import benchmark_input_path


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def cache_digest(root):
    rows = [[path.relative_to(root).as_posix(), digest(path)]
            for path in sorted(root.rglob("*.json"))]
    return {
        "count": len(rows),
        "sha256": hashlib.sha256(
            json.dumps(rows, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
        ).hexdigest(),
    }


def main():
    data = BENCHMARK / "data"
    pin_file = BENCHMARK / "releases/pre_refactor/freeze_manifest.json"
    freeze = json.loads(pin_file.read_text(encoding="utf-8"))
    repository = BENCHMARK.parents[1]
    for name, expected in freeze["files_sha256"].items():
        if digest(benchmark_input_path(repository, name)) != expected:
            raise ValueError(f"File differs from freeze: {name}")
    for name, expected in freeze["trees"].items():
        destination = benchmark_input_path(repository, name)
        if cache_digest(destination) != expected:
            raise ValueError(f"OCR cache differs from freeze: {destination}")
    print("Frozen chunks, Gold and OCR caches verified")
    development = data / "development"
    manifest = json.loads((BENCHMARK / "manifest.json").read_text(encoding="utf-8-sig"))
    for name in ("sealed/value_period_gold.jsonl", "sealed/extracted_provenance.jsonl"):
        recorded = BENCHMARK.relative_to(repository) / name
        if digest(benchmark_input_path(repository, str(recorded))) != manifest["hashes"][name]:
            raise ValueError(f"Development artifact differs from manifest: {name}")
    print("Development Gold and extracted provenance verified")
    split = development / "source/pdf_split_manifest.jsonl"
    split_rows = [json.loads(line) for line in split.read_text(encoding="utf-8-sig").splitlines() if line.strip()]
    for row in split_rows:
        if digest(benchmark_input_path(repository, row["relative_path"])) != row["sha256"]:
            raise ValueError(f"Development PDF differs from split manifest: {row['relative_path']}")
    print(f"development: {len(split_rows)} pinned PDF hashes verified")
    for population, directory in (
        ("adaptation_test", data / "adaptation/pdf"),
        ("final", data / "final_test/pdf"),
    ):
        for name, expected in freeze["pdf_pins"][population].items():
            if digest(directory / name) != expected:
                raise ValueError(f"PDF differs from freeze: {directory / name}")
        print(f"{population}: {len(freeze['pdf_pins'][population])} pinned PDF hashes verified")
    archived = BENCHMARK / "releases/pre_refactor/sgstr_source.tar.gz"
    original = BENCHMARK / "evaluation/sgstr_freeze_20261125/sgstr_source.tar.gz"
    if digest(archived) != freeze["files_sha256"][original.relative_to(repository).as_posix()]:
        raise ValueError("Pre-refactor source snapshot differs from freeze")
    print("Pre-refactor source snapshot integrity verified")


if __name__ == "__main__":
    main()
