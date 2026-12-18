"""Compatibility entry for earlier benchmark commands."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[4]))
from src.sgstr import temporal_pipeline as _implementation
from src.sgstr.temporal_pipeline import main


def __getattr__(name):
    return getattr(_implementation, name)

if __name__ == "__main__":
    raise SystemExit(main())
