from __future__ import annotations

import sys
from pathlib import Path


BASELINE_DIR = Path(__file__).resolve().parents[1]
REPO_ROOT = next(
    path for path in (BASELINE_DIR, *BASELINE_DIR.parents)
    if (path / "config.py").is_file() and (path / "src").is_dir()
)
for path in (str(BASELINE_DIR), str(REPO_ROOT)):
    if path not in sys.path:
        sys.path.insert(0, path)

