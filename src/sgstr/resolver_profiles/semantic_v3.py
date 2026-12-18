"""SG-STR E2 configuration: SEMANTIC_V3."""

from .config import E2Config

CONFIG = E2Config(
    name="SEMANTIC_V3",
    resolver="SELECTIVE",
    relative_source_context=True,
)
