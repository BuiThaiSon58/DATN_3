"""UTF-8 JSONL input/output."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Iterable


def _strip_json_comments(content: str) -> str:
    """Remove JSONC comments in memory while preserving strings and line numbers."""
    output: list[str] = []
    index = 0
    in_string = False
    escaped = False
    while index < len(content):
        character = content[index]
        following = content[index + 1] if index + 1 < len(content) else ""
        if in_string:
            output.append(character)
            if escaped:
                escaped = False
            elif character == "\\":
                escaped = True
            elif character == '"':
                in_string = False
            index += 1
            continue
        if character == '"':
            in_string = True
            output.append(character)
            index += 1
            continue
        if character == "/" and following == "/":
            while index < len(content) and content[index] not in "\r\n":
                index += 1
            continue
        if character == "/" and following == "*":
            index += 2
            while index < len(content) - 1 and content[index:index + 2] != "*/":
                output.append("\n" if content[index] == "\n" else " ")
                index += 1
            index = min(len(content), index + 2)
            continue
        output.append(character)
        index += 1
    return "".join(output)


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    """Read JSONL, a JSON array, or a read-only stream of pretty JSON objects."""
    content = _strip_json_comments(path.read_text(encoding="utf-8"))
    if content.lstrip().startswith("["):
        value = json.loads(content)
        if not isinstance(value, list) or not all(isinstance(row, dict) for row in value):
            raise ValueError(f"Expected a JSON array of objects in {path}")
        return value
    try:
        return [json.loads(line) for line in content.splitlines() if line.strip()]
    except json.JSONDecodeError:
        decoder = json.JSONDecoder()
        rows: list[dict[str, Any]] = []
        position = 0
        while position < len(content):
            while position < len(content) and content[position].isspace():
                position += 1
            if position >= len(content):
                break
            try:
                value, position = decoder.raw_decode(content, position)
            except json.JSONDecodeError as exc:
                raise ValueError(f"Invalid JSON stream in {path}: {exc}") from exc
            if not isinstance(value, dict):
                raise ValueError(f"Expected JSON objects in {path}")
            rows.append(value)
        return rows


def iter_jsonl(path: Path) -> Iterable[dict[str, Any]]:
    """Yield JSON objects without loading the full file."""
    with path.open(encoding="utf-8") as handle:
        for line_number, line in enumerate(handle, 1):
            if not line.strip():
                continue
            try:
                yield json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(f"Invalid JSON at {path}:{line_number}: {exc}") from exc


def write_jsonl(path: Path, rows: Iterable[dict[str, Any]]) -> None:
    """Write objects as deterministic UTF-8 JSONL."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\n") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False, sort_keys=False) + "\n")
