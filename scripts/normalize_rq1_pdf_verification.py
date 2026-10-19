"""Normalize audit-only PDF flags without running any experiment.

Only legacy false flags become null. All other JSON values and all data files
outside the explicit allowlist must remain unchanged. Existing positive flags
are retained as recorded evidence, not a new PDF inspection.
"""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
BASE = Path("data/output/rq1")
ANALYSIS = BASE / "rq1b/v2/error_analysis"
FILES = (
    ANALYSIS / "chunk_provenance_comparison.jsonl",
    ANALYSIS / "gold_pair_error_audit.jsonl",
    ANALYSIS / "representative_cases.jsonl",
    BASE / "rq1a/v2/method_evidence/hard_gold_evidence.jsonl",
    BASE / "rq1a/v2/method_evidence/soft_gold_evidence.jsonl",
    BASE / "rq1b/v2/method_evidence/hard_extracted_evidence.jsonl",
    BASE / "rq1b/v2/method_evidence/soft_extracted_evidence.jsonl",
)
MANIFEST = ANALYSIS / "manifest.json"
FLAG = re.compile(rb'("pdf_verified"\s*:\s*)false\b')


def digest(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def normalize(value):
    if isinstance(value, dict):
        return {key: (None if key == "pdf_verified" and item is False
                      else normalize(item)) for key, item in value.items()}
    if isinstance(value, list):
        return [normalize(item) for item in value]
    return value


def rows(raw: bytes):
    return [json.loads(line) for line in raw.decode("utf-8").splitlines() if line.strip()]


def main() -> None:
    # Read and validate every proposed change before writing anything.
    staged = {}
    for relative in FILES:
        path = ROOT / relative
        original = path.read_bytes()
        updated, count = FLAG.subn(rb'\1null', original)
        assert rows(updated) == normalize(rows(original)), relative
        staged[relative] = (updated, count)

    manifest_path = ROOT / MANIFEST
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    updated_manifest = json.loads(json.dumps(manifest))
    for relative, (raw, _) in staged.items():
        if relative.parent == ANALYSIS and relative.name in manifest["output_sha256"]:
            updated_manifest["output_sha256"][relative.name] = hashlib.sha256(raw).hexdigest()
    # Generation time, input hashes, seed, resamples and experiment metadata stay intact.
    assert {k: v for k, v in updated_manifest.items() if k != "output_sha256"} == {
        k: v for k, v in manifest.items() if k != "output_sha256"}

    allowed = {ROOT / path for path in FILES} | {manifest_path}
    protected = {p: digest(p) for p in (ROOT / "data").rglob("*")
                 if p.is_file() and p not in allowed}
    print(f"Protected data files hashed: {len(protected)}", flush=True)
    for relative, (raw, count) in staged.items():
        path = ROOT / relative
        if path.read_bytes() != raw:
            path.write_bytes(raw)
        print(f"{relative.as_posix()}: {count} false -> null", flush=True)
    if updated_manifest != manifest:
        manifest_path.write_text(json.dumps(updated_manifest, ensure_ascii=False, indent=2) + "\n",
                                 encoding="utf-8")

    for path, previous in protected.items():
        assert digest(path) == previous, f"Protected file changed: {path}"
    assert {p for p in (ROOT / "data").rglob("*") if p.is_file()} == set(protected) | allowed
    for relative, (raw, _) in staged.items():
        assert (ROOT / relative).read_bytes() == raw
    pair_rows = rows((ROOT / ANALYSIS / "gold_pair_error_audit.jsonl").read_bytes())
    assert len(pair_rows) == 97
    assert sum(r["pdf_verified"] is True for r in pair_rows) == 2
    assert sum(r["pdf_verified"] is None for r in pair_rows) == 95
    print("PASS: protected data unchanged; only PDF flags and corresponding manifest hashes changed.")


if __name__ == "__main__":
    main()
