from __future__ import annotations

import sys
import unittest
from pathlib import Path


FORK_ROOT = Path(__file__).resolve().parents[1]
if str(FORK_ROOT) not in sys.path:
    sys.path.insert(0, str(FORK_ROOT.parents[1]))

from src.geometry.parsing.pdf_parser import native_words_from_page  # noqa: E402
from src.geometry.parsing.period_parser import normalize_period_header  # noqa: E402
from src.geometry.parsing.table_layout_parser import StructuredValue  # noqa: E402
from src.geometry.schemas.models import EvidencePeriod, OCRWord, PageData  # noqa: E402


class NativeGeometryTests(unittest.TestCase):
    def test_native_words_are_scaled_to_render_pixels(self) -> None:
        import pymupdf as fitz

        document = fitz.open()
        try:
            page = document.new_page(width=612, height=792)
            page.insert_text((72, 72), "31/03/2026 1.234.567")
            words, width, height = native_words_from_page(page, 250)
        finally:
            document.close()

        self.assertGreaterEqual(len(words), 2)
        self.assertEqual(width, 2125)
        self.assertEqual(height, 2750)
        self.assertTrue(all(word.width > 0 and word.height > 0 for word in words))
        self.assertTrue(all(word.confidence == 100.0 for word in words))

    def test_page_data_exposes_source_words_and_legacy_alias(self) -> None:
        word = OCRWord("2026", 100.0, 10, 20, 30, 12, 0, 0, 0, 0)
        page = PageData(
            document_id="D", page=1, text="2026",
            source_words=(word,), geometry_source="native",
            image_width=100, image_height=200,
        )
        self.assertEqual(page.source_words, (word,))
        self.assertEqual(page.ocr_words, (word,))
        serialized = page.to_dict()
        self.assertEqual(serialized["geometry_source"], "native")
        self.assertIn("source_words", serialized)


class ValueGeometryTests(unittest.TestCase):
    def test_structured_value_serializes_value_and_header_geometry(self) -> None:
        period = EvidencePeriod(
            type="POINT_IN_TIME", label="2026-03-31", date="2026-03-31",
            raw_text="31/03/2026", role="TABLE_PERIOD",
            source="TABLE_COLUMN_HEADER",
        )
        value = StructuredValue(
            period=period,
            raw_value="1.234.567",
            source_bbox={"left": 400, "top": 500, "right": 470, "bottom": 520},
            source_column_ordinal=0,
            raw_temporal_header="31/03/2026",
            child_header_bbox={"left": 390, "top": 300, "right": 480, "bottom": 330},
            parent_header="Tại ngày",
            parent_header_bbox={"left": 350, "top": 260, "right": 500, "bottom": 290},
        )
        serialized = value.to_dict()
        self.assertEqual(serialized["source_column_ordinal"], 0)
        self.assertEqual(serialized["source_bbox"]["left"], 400)
        self.assertEqual(serialized["raw_temporal_header"], "31/03/2026")
        self.assertEqual(serialized["parent_header"], "Tại ngày")


class PeriodHeaderTests(unittest.TestCase):
    def test_dotted_financial_date_is_unambiguous(self) -> None:
        self.assertEqual(normalize_period_header("30.9.2025"), "2025-09-30")

    def test_pdf_text_layer_t_separator_is_normalized(self) -> None:
        self.assertEqual(normalize_period_header("30t09t2025"), "2025-09-30")
        self.assertEqual(normalize_period_header("31t03/2025"), "2025-03-31")

    def test_non_unique_corruption_is_not_guessed(self) -> None:
        self.assertIsNone(normalize_period_header("01t0|2025"))


if __name__ == "__main__":
    unittest.main()
