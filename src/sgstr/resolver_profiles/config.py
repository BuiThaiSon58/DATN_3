"""Configuration options for the shared SG-STR E2 resolver."""

from dataclasses import dataclass
from typing import Literal


@dataclass(frozen=True)
class E2Config:
    name: str
    resolver: Literal["BASELINE", "SCOPED_RULES", "SEMANTIC", "SELECTIVE"]
    explicit_starts: bool = False
    duration_endpoint: bool = False
    local_cues: bool = False
    parent_inside_table: bool = False
    explicit_quarter: bool = False
    relative_source_context: bool = False
