"""Paragraph-aware text chunking that avoids sentence cuts where possible."""

from __future__ import annotations

import re

from src.parsing.text_parser import normalize_page_text
from src.parsing.evidence_period_parser import extract_evidence_periods
from src.schemas.models import Chunk, ChunkContext, Document, PipelineConfig, TextSource


SENTENCE_BOUNDARY = re.compile(r"(?<=[.!?。])\s+(?=[A-ZÀ-Ỹ0-9])")


def split_paragraphs(text: str) -> list[str]:
    """Split on blank lines, falling back to line-level blocks for PDF text."""
    normalized = normalize_page_text(text)
    if not normalized:
        return []
    blocks = [re.sub(r"\s+", " ", block).strip() for block in re.split(r"\n\s*\n", normalized)]
    if len(blocks) == 1:
        lines = [line.strip() for line in normalized.splitlines() if line.strip()]
        blocks = lines if len(lines) > 1 else blocks
    return [block for block in blocks if block]


def _split_long_text(text: str, max_chars: int) -> list[str]:
    if len(text) <= max_chars:
        return [text]
    sentences = SENTENCE_BOUNDARY.split(text)
    if len(sentences) == 1:
        sentences = re.split(r"(?<=[,;:])\s+", text)
    pieces: list[str] = []
    current = ""
    for sentence in sentences:
        if len(sentence) > max_chars:
            if current:
                pieces.append(current)
                current = ""
            words = sentence.split()
            word_piece = ""
            for word in words:
                candidate = f"{word_piece} {word}".strip()
                if word_piece and len(candidate) > max_chars:
                    pieces.append(word_piece)
                    word_piece = word
                else:
                    word_piece = candidate
            if word_piece:
                pieces.append(word_piece)
            continue
        candidate = f"{current} {sentence}".strip()
        if current and len(candidate) > max_chars:
            pieces.append(current)
            current = sentence
        else:
            current = candidate
    if current:
        pieces.append(current)
    return pieces


def merge_paragraphs(paragraphs: list[str], config: PipelineConfig) -> list[str]:
    """Merge short adjacent paragraphs until target size, then split long ones."""
    expanded = [piece for paragraph in paragraphs for piece in _split_long_text(paragraph, config.max_chars)]
    chunks: list[str] = []
    current = ""
    for paragraph in expanded:
        candidate = f"{current}\n\n{paragraph}".strip()
        should_flush = current and (len(candidate) > config.max_chars or len(current) >= config.target_chars)
        if should_flush:
            chunks.append(current)
            current = paragraph
        else:
            current = candidate
    if current:
        if chunks and len(current) < config.min_chars and len(chunks[-1]) + len(current) + 2 <= config.max_chars:
            chunks[-1] = f"{chunks[-1]}\n\n{current}"
        else:
            chunks.append(current)
    return chunks


def make_chunk_id(document_id: str, page: int, chunk_type: str, index: int) -> str:
    """Create a deterministic ID from stable source coordinates."""
    label = "table" if chunk_type == "table_row" else "text"
    return f"{document_id}_p{page:04d}_{label}_{index:03d}"


def chunk_page_text(
    text: str, document: Document, page: int, config: PipelineConfig,
    text_source: TextSource = "native",
    section: str | None = None,
) -> list[Chunk]:
    """Create ordered semantic text chunks for one page."""
    contents = merge_paragraphs(split_paragraphs(text), config)
    provenance = None
    return [Chunk(
        chunk_id=make_chunk_id(document.document_id, page, "text", index),
        document_id=document.document_id, source_file=document.file, page=page,
        chunk_type="text", text_source=text_source, text=content,
        context=ChunkContext(
            section=section, statement_type=section,
            evidence_periods=tuple(period.to_dict() for period in extract_evidence_periods(content)),
        ),
        document_metadata=document.metadata, provenance=provenance,
    ) for index, content in enumerate(contents, 1)]
