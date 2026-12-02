"""Verify that relocated benchmark paths match frozen inputs."""

import hashlib
import json
from pathlib import Path

from _experiment import BENCHMARK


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
    old = BENCHMARK / "deferred/annotated_35pdf_set_not_in_use"
    final = BENCHMARK / "final data"
    data = BENCHMARK / "data"
    pin_file = BENCHMARK / "releases/pre_refactor/freeze_manifest.json"
    freeze = json.loads(pin_file.read_text(encoding="utf-8"))
    repository = BENCHMARK.parents[1]
    for name, expected in freeze["files_sha256"].items():
        if digest(repository / name) != expected:
            raise ValueError(f"File differs from freeze: {name}")
    aliases = {
        old / "chunking": data / "adaptation/chunks",
        final / "gold/chunking": data / "final_test/chunks",
    }
    for source, destination in aliases.items():
        for file in source.rglob("*"):
            if file.is_file() and not file.samefile(destination / file.relative_to(source)):
                raise ValueError(f"Input alias diverged: {file}")
        if cache_digest(destination / "ocr_cache") != freeze["trees"][
            (source / "ocr_cache").relative_to(repository).as_posix()
        ]:
            raise ValueError(f"OCR cache differs from freeze: {destination}")
    for dataset, source, gold in (("adaptation", old, old), ("final_test", final, final / "gold")):
        target = data / dataset
        pdfs = sorted(source.glob("*.pdf"))
        for file in pdfs:
            if not file.samefile(target / "pdf" / file.name):
                raise ValueError(f"PDF alias diverged: {file}")
        if digest(target / "gold/value_period_gold.jsonl") != freeze["files_sha256"][
            (gold / "value_period_gold.jsonl").relative_to(repository).as_posix()
        ]:
            raise ValueError(f"Gold differs from freeze: {target}")
        print(f"{dataset}: {len(pdfs)} PDF aliases, frozen Gold and OCR cache verified")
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
