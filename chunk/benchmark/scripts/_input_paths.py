"""Resolve historical inputs for benchmark entry points using the shared mapping."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from src.benchmark_paths import benchmark_input_path, result_input_path
