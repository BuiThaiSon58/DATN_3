"""Deterministic spatial grouping primitives for OCR words."""

from __future__ import annotations

from dataclasses import dataclass
from statistics import median

from src.schemas.models import OCRWord


@dataclass(frozen=True)
class OCRLine:
    words: tuple[OCRWord, ...]

    @property
    def text(self) -> str:
        return " ".join(word.text for word in self.words)

    @property
    def left(self) -> int:
        return min(word.left for word in self.words)

    @property
    def right(self) -> int:
        return max(word.right for word in self.words)

    @property
    def top(self) -> int:
        return min(word.top for word in self.words)

    @property
    def bottom(self) -> int:
        return max(word.bottom for word in self.words)

    @property
    def center_y(self) -> float:
        return (self.top + self.bottom) / 2


def _vertical_overlap(word: OCRWord, line_words: list[OCRWord]) -> float:
    top = max(word.top, min(item.top for item in line_words))
    bottom = min(word.bottom, max(item.bottom for item in line_words))
    overlap = max(0, bottom - top)
    return overlap / max(1, min(word.height, max(item.height for item in line_words)))


def group_words_into_lines(
    words: list[OCRWord] | tuple[OCRWord, ...],
    y_tolerance_ratio: float = 0.5,
) -> list[OCRLine]:
    """Group words by vertical geometry instead of trusting Tesseract line IDs."""
    if not words:
        return []
    heights = [word.height for word in words if word.height > 0]
    typical_height = median(heights) if heights else 1.0
    groups: list[list[OCRWord]] = []
    for word in sorted(words, key=lambda item: (item.center_y, item.left)):
        best_index: int | None = None
        best_distance = float("inf")
        for index, group in enumerate(groups):
            center = sum(item.center_y for item in group) / len(group)
            distance = abs(word.center_y - center)
            if (_vertical_overlap(word, group) >= 0.35 or distance <= typical_height * y_tolerance_ratio) and distance < best_distance:
                best_index, best_distance = index, distance
        if best_index is None:
            groups.append([word])
        else:
            groups[best_index].append(word)
    lines = [OCRLine(tuple(sorted(group, key=lambda item: item.left))) for group in groups]
    return sorted(lines, key=lambda line: (line.top, line.left))


def group_lines_into_regions(lines: list[OCRLine], gap_ratio: float = 2.5) -> list[list[OCRLine]]:
    """Split lines at unusually large vertical gaps."""
    if not lines:
        return []
    heights = [max(1, line.bottom - line.top) for line in lines]
    gap_limit = median(heights) * gap_ratio
    regions: list[list[OCRLine]] = [[lines[0]]]
    for line in lines[1:]:
        if line.top - regions[-1][-1].bottom > gap_limit:
            regions.append([line])
        else:
            regions[-1].append(line)
    return regions


def detect_column_positions(lines: list[OCRLine], minimum_occurrences: int = 3,
                            tolerance: float = 30.0) -> list[float]:
    """Cluster right edges of numeric words into recurring column positions."""
    clusters: list[list[float]] = []
    for line in lines:
        for word in line.words:
            if not any(character.isdigit() for character in word.text):
                continue
            position = float(word.right)
            cluster = next((item for item in clusters if abs(sum(item) / len(item) - position) <= tolerance), None)
            if cluster is None:
                clusters.append([position])
            else:
                cluster.append(position)
    return sorted(sum(cluster) / len(cluster) for cluster in clusters if len(cluster) >= minimum_occurrences)


def align_words_to_columns(words: list[OCRWord] | tuple[OCRWord, ...], columns: list[float],
                           tolerance: float) -> dict[int, list[OCRWord]]:
    """Assign words to the nearest column by right-edge alignment."""
    aligned: dict[int, list[OCRWord]] = {index: [] for index in range(len(columns))}
    for word in words:
        if not columns:
            break
        index = min(range(len(columns)), key=lambda item: abs(word.right - columns[item]))
        if abs(word.right - columns[index]) <= tolerance:
            aligned[index].append(word)
    return aligned

