"""SG-STR E2 configuration: ABC."""

from .config import E2Config

CONFIG = E2Config(
    name="ABC",
    resolver="SCOPED_RULES",
    explicit_starts=True,
    duration_endpoint=True,
)
