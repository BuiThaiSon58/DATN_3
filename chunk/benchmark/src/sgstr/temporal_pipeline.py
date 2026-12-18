"""Compatibility entry for the SG-STR benchmark."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[4]))
from src.sgstr.temporal_pipeline import main

if __name__ == "__main__":
    raise SystemExit(main())
