from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path


BENCHMARK = Path(__file__).resolve().parents[2]


def test_dry_run_does_not_require_ollama(tmp_path: Path) -> None:
    output = tmp_path / "dry_run"
    command = [
        sys.executable,
        str(BENCHMARK / "scripts" / "c2" / "run_c2.py"),
        "--dry-run",
        "--split",
        "dev",
        "--limit",
        "1",
        "--output-dir",
        str(output),
    ]
    result = subprocess.run(command, cwd=BENCHMARK.parents[1], capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
    manifest = json.loads((output / "run_manifest.json").read_text(encoding="utf-8"))
    assert manifest["status"] == "DRY_RUN_COMPLETE"
    assert manifest["ollama_called"] is False
    assert manifest["record_count"] == 1
    assert manifest["access_policy"]["reference_labels_opened"] is False
    assert not (output / "normalized_output.jsonl").exists()


def test_held_out_requires_explicit_permission(tmp_path: Path) -> None:
    command = [
        sys.executable,
        str(BENCHMARK / "scripts" / "c2" / "run_c2.py"),
        "--dry-run",
        "--split",
        "test",
        "--limit",
        "1",
        "--output-dir",
        str(tmp_path / "test"),
    ]
    result = subprocess.run(command, cwd=BENCHMARK.parents[1], capture_output=True, text=True)
    assert result.returncode != 0
    assert "--allow-held-out" in result.stderr
