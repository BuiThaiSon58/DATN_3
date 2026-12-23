"""Optional OCR rows and independent pointers into native passages."""
import logging
import re

import pymupdf

from src.geometry.chunking.table_chunker import chunk_structured_rows
from src.geometry.parsing.table_layout_parser import detect_financial_table
from src.parsing.layout_parser import group_words_into_lines
from src.parsing.ocr import ocr_page
from .finance import amount, plain

LOG = logging.getLogger(__name__)


def financial_lines(page, config):
    for line in group_words_into_lines(page.source_words, config.line_y_tolerance_ratio):
        words = line.words
        cells = [w for w in words if len(w.text) >= 5 and amount(w.text, "VND") is not None]
        if len(cells) < 2 or not any(c.isalpha() for c in line.text):
            continue
        codes = [i for i, w in enumerate(words) if w.left < cells[0].left
                 and re.fullmatch(r"\d{2,3}", w.text)]
        yield line, cells, codes


def aligned(word, box):
    if not box:
        return False
    x = (word.left + word.right) / 2
    return (box["left"] <= x <= box["right"] and
            word.top <= (box["top"] + box["bottom"]) / 2 <= word.bottom and
            word.left <= (box["left"] + box["right"]) / 2 <= word.right)


def match_line(ctx, lines):
    values = ctx.get("values") or []
    matches = []
    for line, cells, codes in lines:
        if len(codes) != 1 or len(cells) != len(values):
            continue
        i = codes[0]
        if not i or line.words[i].text != str(ctx.get("code")):
            continue
        if not all(aligned(w, v.get("source_bbox")) for w, v in zip(cells, values)):
            continue
        label = " ".join(w.text for w in line.words[:i])
        conflict = any(amount(w.text, "VND") != amount(v.get("raw_value"), "VND")
                       for w, v in zip(cells, values))
        matches.append((line.text, label, conflict))
    return matches[0] if len(matches) == 1 else None


class DualSource:
    def __init__(self):
        self.matches = {}

    def __call__(self, path, document, page, layout, start, config, cache):
        lines = list(financial_lines(page, config))
        rows = layout.rows if layout else ()
        if not lines:
            return []
        if len(lines) < 2 and not (lines[0][2] and "ma so" in plain(page.text)):
            return []
        if len(rows) >= len(lines) and all(
                r.values and all(v.period.type in ("POINT_IN_TIME", "RANGE") for v in r.values)
                for r in rows):
            return []
        try:
            with pymupdf.open(path) as pdf:
                result = ocr_page(pdf[page.page - 1], document_id=document.document_id,
                                  page_number=page.page, config=config, cache_dir=cache).page_result
            parsed = detect_financial_table(
                result.text, result.words, result.width, page=page.page, page_height=result.height,
                reporting_period_detail=document.reporting_period_detail, config=config)
            chunks = chunk_structured_rows(parsed.rows, document, page.page, start, "ocr")
            if not result.applied_rotation and abs(result.width - page.image_width) <= 2 and abs(
                    result.height - page.image_height) <= 2:
                for chunk in chunks:
                    match = match_line(chunk.to_dict()["context"], lines)
                    if match:
                        self.matches[chunk.chunk_id] = match
            LOG.info("Supplemental OCR page %s produced %s rows", page.page, len(chunks))
            return chunks
        except Exception:
            LOG.warning("Supplemental OCR failed on page %s", page.page, exc_info=True)
            return []

    def links(self, chunks):
        for row in chunks:
            key = row["chunk_id"]
            if key not in self.matches:
                continue
            line, label, conflict = self.matches[key]
            passages = [r for r in chunks if r["chunk_type"] == "text" and r["text_source"] == "native"
                        and r["document_id"] == row["document_id"] and r["page"] == row["page"]
                        and (" " + plain(r["text"]) + " ").count(" " + plain(line) + " ") == 1]
            if len(passages) == 1:
                yield dict(chunk_id=key, native_partner=passages[0]["chunk_id"],
                           native_label=label, native_conflict=conflict)
