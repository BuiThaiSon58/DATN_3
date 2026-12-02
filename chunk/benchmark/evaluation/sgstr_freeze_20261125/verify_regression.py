"""Compare completed adaptation/test runs with the retained reference runs."""

import argparse
import json
import sys
from pathlib import Path

BENCHMARK = Path(__file__).resolve().parents[2]
REPOSITORY = BENCHMARK.parents[1]
sys.path.insert(0, str(BENCHMARK / "scripts"))
from _input_paths import benchmark_input_path  # noqa: E402


FILES = (
    "decisions.jsonl",
    "source_evidence.jsonl",
    "gold_evaluation_records.jsonl",
)


def index_records(path: Path) -> dict:
    if not path.is_file():
        absolute = path.resolve()
        if absolute.is_relative_to(REPOSITORY):
            path = benchmark_input_path(REPOSITORY, absolute.relative_to(REPOSITORY).as_posix())
    records = {}
    with path.open(encoding="utf-8-sig") as source:
        for line in source:
            if not line.strip():
                continue
            row = json.loads(line)
            chunk_id = row["chunk_id"]
            if chunk_id in records:
                raise ValueError(f"Duplicate chunk_id {chunk_id} in {path}")
            records[chunk_id] = row
    return records


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reference", type=Path)
    parser.add_argument("replay", type=Path)
    args = parser.parse_args()
    results = {}
    for filename in FILES:
        before = index_records(args.reference / filename)
        after = index_records(args.replay / filename)
        changed = [key for key in sorted(before.keys() & after.keys()) if before[key] != after[key]]
        results[filename] = {
            "reference_records": len(before),
            "replay_records": len(after),
            "missing": sorted(before.keys() - after.keys()),
            "extra": sorted(after.keys() - before.keys()),
            "changed": changed,
        }
    print(json.dumps(results, indent=2))
    return int(any(row["missing"] or row["extra"] or row["changed"] for row in results.values()))


if __name__ == "__main__":
    raise SystemExit(main())
