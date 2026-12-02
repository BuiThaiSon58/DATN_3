"""SG-STR E2 configuration: SEMANTIC_V2."""

from .config import E2Config

CONFIG = E2Config(
    name="SEMANTIC_V2",
    resolver="SEMANTIC",
    explicit_starts=True,
    local_cues=True,
    parent_inside_table=True,
    explicit_quarter=True,
)
