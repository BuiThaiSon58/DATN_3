"""Shared deterministic I/O and validation helpers for RQ1a."""

from __future__ import annotations

import hashlib
import json
import math
import os
import tempfile
from pathlib import Path
from typing import Any, Iterable


JsonObject = dict[str, Any]
Issue = dict[str, Any]

EXPECTED_QUERY_IDS = tuple(
    [f"Q{number:03d}" for number in range(1, 23)]
    + [f"Q{number:03d}" for number in range(25, 90)]
)
EXPECTED_QUERY_ID_SET = frozenset(EXPECTED_QUERY_IDS)
RETIRED_QUERY_IDS = frozenset({"Q023", "Q024"})


def issue(message: str, **details: Any) -> Issue:
    """Return a stable issue record without null detail fields."""
    return {"message": message, **{key: value for key, value in details.items() if value is not None}}


def query_fingerprint(queries: Iterable[JsonObject]) -> str:
    """Hash only retrieval-owned query IDs and text, excluding all Gold fields."""
    payload = json.dumps(
        [{"query_id": row["query_id"], "query": row["query"]} for row in queries],
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
    ).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def read_json_records(path: Path) -> tuple[list[JsonObject], list[Issue]]:
    """Read a JSON array or an adjacent stream of compact/pretty JSON objects."""
    try:
        content = path.read_text(encoding="utf-8-sig")
    except OSError as exc:
        return [], [issue(f"Cannot read {path}: {exc}", file=str(path))]

    stripped = content.lstrip()
    if stripped.startswith("["):
        try:
            value = json.loads(content)
        except json.JSONDecodeError as exc:
            return [], [
                issue(
                    exc.msg,
                    file=str(path),
                    line=exc.lineno,
                    column=exc.colno,
                    character=exc.pos,
                )
            ]
        if not isinstance(value, list):
            return [], [issue("Top-level JSON value must be an array.", file=str(path))]
        rows: list[JsonObject] = []
        errors: list[Issue] = []
        for index, row in enumerate(value):
            if isinstance(row, dict):
                rows.append(row)
            else:
                errors.append(issue("Array item must be an object.", file=str(path), index=index))
        return rows, errors

    decoder = json.JSONDecoder()
    rows = []
    position = 0
    while position < len(content):
        while position < len(content) and content[position].isspace():
            position += 1
        if position >= len(content):
            break
        start = position
        line = content.count("\n", 0, start) + 1
        try:
            value, position = decoder.raw_decode(content, start)
        except json.JSONDecodeError as exc:
            return rows, [
                issue(
                    exc.msg,
                    file=str(path),
                    line=exc.lineno,
                    column=exc.colno,
                    character=exc.pos,
                )
            ]
        if not isinstance(value, dict):
            return rows, [
                issue(
                    "Each JSON stream value must be an object.",
                    file=str(path),
                    line=line,
                    character=start,
                    actual_type=type(value).__name__,
                )
            ]
        rows.append(value)
    return rows, []


def sha256_file(path: Path) -> str:
    """Return the SHA-256 digest of a file."""
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def text_sha256(text: str) -> str:
    """Hash exact UTF-8 text for content identity checks."""
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def atomic_write_bytes(path: Path, content: bytes) -> None:
    """Atomically replace a file after its complete content is ready."""
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            "wb", dir=path.parent, prefix=f".{path.name}.", suffix=".tmp", delete=False
        ) as handle:
            temporary = Path(handle.name)
            handle.write(content)
            handle.flush()
            os.fsync(handle.fileno())
        temporary.replace(path)
    except Exception:
        if temporary is not None:
            temporary.unlink(missing_ok=True)
        raise


def atomic_write_json(path: Path, value: JsonObject) -> None:
    """Write readable UTF-8 JSON atomically."""
    content = (json.dumps(value, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    atomic_write_bytes(path, content)


def atomic_write_jsonl(path: Path, rows: Iterable[JsonObject]) -> None:
    """Write strict one-object-per-line UTF-8 JSONL atomically."""
    content = "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows)
    atomic_write_bytes(path, content.encode("utf-8"))


def duplicate_values(values: Iterable[str]) -> list[str]:
    """Return sorted values appearing more than once."""
    seen: set[str] = set()
    duplicates: set[str] = set()
    for value in values:
        if value in seen:
            duplicates.add(value)
        seen.add(value)
    return sorted(duplicates)


def is_finite_number(value: Any) -> bool:
    """Return true only for finite int/float values, excluding booleans."""
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def ensure_distinct_paths(*paths: Path) -> None:
    """Reject colliding input/output paths before any write."""
    resolved = [path.resolve() for path in paths]
    if len(resolved) != len(set(resolved)):
        raise ValueError("Input and output paths must be distinct.")
