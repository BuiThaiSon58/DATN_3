"""Small dependency-free BM25 index."""

from __future__ import annotations

import math
import re
from collections import Counter
from typing import Any

from src.parsing.date_role_classifier import fold_vietnamese


TOKEN_RE = re.compile(r"[a-z0-9]+")


def tokenize(text: str) -> list[str]:
    return TOKEN_RE.findall(fold_vietnamese(text).casefold())


def searchable_text(chunk: dict[str, Any]) -> str:
    context = chunk.get("context") if isinstance(chunk.get("context"), dict) else {}
    parts = [
        str(chunk.get("text") or ""), str(context.get("row_label") or ""),
        str(context.get("table_title") or ""), str(context.get("section") or ""),
    ]
    return " ".join(part for part in parts if part)


class BM25Index:
    """Pre-computed Okapi BM25 statistics for an immutable chunk list."""

    def __init__(self, chunks: list[dict[str, Any]], k1: float = 1.5, b: float = 0.75):
        self.chunks = chunks
        self.k1 = k1
        self.b = b
        self.term_frequencies = [Counter(tokenize(searchable_text(chunk))) for chunk in chunks]
        self.lengths = [sum(values.values()) for values in self.term_frequencies]
        self.average_length = sum(self.lengths) / max(1, len(self.lengths))
        document_frequency: Counter[str] = Counter()
        for values in self.term_frequencies:
            document_frequency.update(values.keys())
        total = len(chunks)
        self.idf = {
            term: math.log(1.0 + (total - frequency + 0.5) / (frequency + 0.5))
            for term, frequency in document_frequency.items()
        }

    @classmethod
    def from_statistics(cls, chunks: list[dict[str, Any]], statistics: dict) -> "BM25Index":
        index = cls.__new__(cls)
        index.chunks = chunks
        index.k1 = 1.5
        index.b = 0.75
        index.term_frequencies = [Counter(values) for values in statistics["term_frequencies"]]
        index.lengths = statistics["lengths"]
        if len(index.term_frequencies) != len(chunks) or len(index.lengths) != len(chunks):
            raise ValueError("BM25 statistics do not match the indexed chunk count")
        index.average_length = statistics["average_length"]
        index.idf = statistics["idf"]
        return index

    def scores(self, query: str) -> list[float]:
        terms = set(tokenize(query))
        scores: list[float] = []
        for frequencies, length in zip(self.term_frequencies, self.lengths):
            score = 0.0
            normalization = self.k1 * (
                1.0 - self.b + self.b * length / max(self.average_length, 1.0)
            )
            for term in terms:
                frequency = frequencies.get(term, 0)
                if frequency:
                    score += self.idf.get(term, 0.0) * (
                        frequency * (self.k1 + 1.0) / (frequency + normalization)
                    )
            scores.append(score)
        return scores

