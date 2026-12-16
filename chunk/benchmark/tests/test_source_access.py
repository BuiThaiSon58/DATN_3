import json
import sys
from pathlib import Path
from types import SimpleNamespace

import pymupdf

BENCH = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(BENCH / "src/sgstr"), str(BENCH.parent / "pipeline_v2")]

import source_access
from src.schemas.models import OCRWord, PipelineConfig


def make_pdf(tmp_path, text=""):
    path = tmp_path / "input.pdf"
    with pymupdf.open() as document:
        page = document.new_page(width=200, height=200)
        if text:
            page.insert_text((12, 24), text, fontsize=4)
        document.save(path)
    return path


def ocr_result():
    word = OCRWord("125000", 94.0, 48, 306, 55, 10, 1, 1, 1, 1)
    return SimpleNamespace(page_result=SimpleNamespace(
        words=[word], text="125000", width=694, height=694, applied_rotation=0,
    ))


def candidate():
    return {"chunk_id": "row", "source_location": {"bbox": {"left": 20, "right": 500, "top": 300, "bottom": 330}},
            "context": {"values": [{"raw_value": "125000"}]}}


def test_native_text_outside_target_table_triggers_ocr(tmp_path, monkeypatch):
    pdf = make_pdf(tmp_path, "This long native heading describes the consolidated financial report and its scope")
    monkeypatch.setattr(source_access, "ocr_page", lambda *args, **kwargs: ocr_result())
    result = source_access.read_document_source(
        pdf, "doc", tmp_path / "cache", {1: [candidate()]}, ocr_config=PipelineConfig(ocr_dpi=250),
    )
    assert result.table_pages[1][1] == "OCR_FALLBACK"
    assert result.page_texts[1] == "125000"
    assert result.audit[0]["ocr_reason"] == "NATIVE_TABLE_COVERAGE_INCOMPLETE"


def test_existing_cache_reused_and_explicitly_ignorable(tmp_path, monkeypatch):
    pdf = make_pdf(tmp_path)
    cache = tmp_path / "p0001_reference.json"
    result = ocr_result().page_result
    cache.write_text(json.dumps({"text": "saved source", "words": [w.to_dict() for w in result.words],
                                 "width": result.width, "height": result.height}), encoding="utf-8")
    calls = []

    def recognize(*args, **kwargs):
        calls.append(kwargs["page_number"])
        return ocr_result()

    monkeypatch.setattr(source_access, "ocr_page", recognize)
    config = PipelineConfig(ocr_dpi=250)
    target = {1: [candidate()]}
    cached = source_access.read_document_source(pdf, "doc", tmp_path, target, ocr_config=config)
    assert cached.table_pages[1][1] == "OCR_CACHE"
    assert cached.page_texts[1] == "saved source"
    assert calls == []
    uncached = source_access.read_document_source(pdf, "doc", tmp_path, target, ocr_config=config, ignore_saved=True)
    assert uncached.table_pages[1][1] == "OCR_FALLBACK"
    assert calls == [1]


def test_failed_ocr_yields_no_usable_geometry(tmp_path, monkeypatch):
    pdf = make_pdf(tmp_path)

    def unavailable(*args, **kwargs):
        raise RuntimeError("OCR engine unavailable")

    monkeypatch.setattr(source_access, "ocr_page", unavailable)
    result = source_access.read_document_source(
        pdf, "doc", tmp_path / "cache", {1: [candidate()]}, ocr_config=PipelineConfig(ocr_dpi=250),
    )
    geometry, source = result.table_pages[1]
    assert source == "SOURCE_UNAVAILABLE"
    assert geometry["words"] == [] and result.page_texts[1] == ""
    assert result.audit[0]["ocr_status"] == "FAILED"
