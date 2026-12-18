"""SG-STR E2 configuration: AB."""

from .config import E2Config

CONFIG = E2Config(
    name="AB",
    resolver="SCOPED_RULES",
    explicit_starts=True,
)
