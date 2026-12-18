"""Compatibility entry for earlier benchmark commands."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[4]))
from src.sgstr.pipeline import *  # re-export the historical bench tooling interface

if __name__ == "__main__":
    raise SystemExit(main())
