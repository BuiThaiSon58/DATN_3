"""Compatibility module for the existing C2 runner and test harness."""

from pathlib import Path as _Path

_source = _Path(__file__).resolve().parents[2] / "src/baselines/c2/ollama_client.py"
__file__ = str(_source)
exec(compile(_source.read_bytes(), __file__, "exec"), globals())
