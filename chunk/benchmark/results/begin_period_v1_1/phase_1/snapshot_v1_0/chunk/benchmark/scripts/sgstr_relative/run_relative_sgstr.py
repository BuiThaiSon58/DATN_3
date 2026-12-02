#!/usr/bin/env python3
"""Compatibility entry point for existing benchmark commands and imports."""

from pathlib import Path as _Path

_source = _Path(__file__).resolve().parents[2] / "src/sgstr/temporal_pipeline.py"
__file__ = str(_source)
exec(compile(_source.read_bytes(), __file__, "exec"), globals())
