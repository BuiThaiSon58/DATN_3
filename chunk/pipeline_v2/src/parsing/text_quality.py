"""Conservative native-text usability checks for OCR fallback decisions."""

from __future__ import annotations

import re
import unicodedata

from src.schemas.models import PipelineConfig


def text_quality_metrics(text: str) -> dict[str, int | float]:
    """Return auditable native-layer metrics without selecting a source."""
    normalized = normalize_extracted_text(text)
    visible = [character for character in normalized if not character.isspace()]
    denominator = max(1, len(visible))
    return {
        "char_count": len(visible),
        "word_count": len(re.findall(r"\S+", normalized)),
        "alpha_ratio": sum(character.isalpha() for character in visible) / denominator,
        "alnum_ratio": sum(character.isalnum() for character in visible) / denominator,
        "printable_ratio": sum(character.isprintable() for character in visible) / denominator,
        "numeric_ratio": sum(character.isdigit() for character in visible) / denominator,
    }


def normalize_extracted_text(text: str) -> str:
    """Apply safe Unicode NFC normalization and preserve meaningful line breaks."""
    normalized = unicodedata.normalize("NFC", text.replace("\r\n", "\n").replace("\r", "\n"))
    lines = [re.sub(r"[\t \u00a0]+", " ", line).strip() for line in normalized.split("\n")]
    output: list[str] = []
    for line in lines:
        if line or (output and output[-1]):
            output.append(line)
    return "\n".join(output).strip()


def _is_signature_only_layer(text: str) -> bool:
    normalized = re.sub(r"\s+", " ", text).casefold()
    strong = "digitally signed by" in normalized or "i am the author of this document" in normalized
    weak = sum(marker in normalized for marker in ("dn:", "reason:", "location:", "date:"))
    return len(normalized) <= 600 and (strong or weak >= 2)


def is_text_usable(
    text: str,
    config: PipelineConfig | int | None = None,
    *,
    min_chars: int | None = None,
    min_alpha_ratio: float = 0.10,
    min_alnum_ratio: float = 0.35,
) -> bool:
    """Decide whether native text represents useful page content.

    Numbers are retained in the denominator but never treated as a reason by
    themselves to reject a financial page.
    """
    if isinstance(config, PipelineConfig):
        effective_min_chars = config.native_min_chars
        min_alpha_ratio = config.native_min_alpha_ratio
        min_alnum_ratio = config.native_min_alnum_ratio
    else:
        effective_min_chars = config if isinstance(config, int) else (min_chars or 50)
    normalized = normalize_extracted_text(text)
    visible = [character for character in normalized if not character.isspace()]
    if len(visible) < effective_min_chars:
        return False
    if _is_signature_only_layer(normalized):
        return False
    alphanumeric = sum(character.isalnum() for character in visible)
    alphabetic = sum(character.isalpha() for character in visible)
    if not visible or alphanumeric / len(visible) < min_alnum_ratio:
        return False
    if alphabetic / len(visible) < min_alpha_ratio:
        return False
    printable = sum(character.isprintable() for character in visible)
    if printable / len(visible) < 0.90:
        return False
    error_chars = sum(character == "�" or unicodedata.category(character) in {"Cc", "Cs", "Co"}
                      for character in visible)
    if error_chars / len(visible) > 0.05:
        return False
    tokens = re.findall(r"\S+", normalized)
    return len(tokens) >= 5
