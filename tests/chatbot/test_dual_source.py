from pathlib import Path
from types import SimpleNamespace
import shutil
import os

import pytest
import pymupdf

from apps.chatbot.backend.app.documents import dual_source as dual, finance, search
from apps.chatbot.backend.app.documents.chunking import ingest_pdf
from src.geometry.chunking import pipeline
from src.geometry.schemas.models import OCRWord, PipelineConfig
from src.settings import ocr_settings


def words(y):
    return tuple(OCRWord(t, 100, x, y, 45, 12, 0, 0, 0, i)
                 for i, (x, t) in enumerate([(5, "Tiền"), (95, "111"), (150, "12.345"), (240, "23.456")]))


def lines():
    return list(dual.financial_lines(SimpleNamespace(source_words=words(50)), PipelineConfig()))


def context():
    return dict(code="111", row_label="Tiên", statement_type="BALANCE_SHEET", unit="VND",
                values=[dict(raw_value=w.text, source_bbox=dict(left=w.left, right=w.right,
                             top=w.top, bottom=w.bottom), period=dict(type="POINT_IN_TIME", date=date))
                        for w, date in zip(words(50)[2:], ["2026-03-31", "2025-12-31"])])


@pytest.mark.parametrize("case", ["code", "columns", "row", "ambiguous"])
def test_refuse_unsafe_links(case):
    ctx, native = context(), lines()
    if case == "code":
        ctx["code"] = "112"
    elif case == "columns":
        ctx["values"].reverse()
    elif case == "row":
        ctx["values"][0]["source_bbox"].update(top=70, bottom=82)
    else:
        native *= 2
    assert dual.match_line(ctx, native) is None


@pytest.mark.parametrize("raw, conflict", [("12.345", False), ("(12.345)", True), ("12.346", True)])
def test_label_error_and_value_conflict(raw, conflict):
    ctx = context()
    ctx["values"][0]["raw_value"] = raw
    _, label, mismatch = dual.match_line(ctx, lines())
    row = dict(chunk_id="ocr", chunk_type="table_row", source_location={"page": 1},
               context=dict(ctx, native_partner="text", native_label=label, native_conflict=mismatch))
    _, u = finance.resolve([row], finance.BY_CODE["111"], ctx["values"][0]["period"], {})
    assert u["conflict"] == conflict
    assert u["value"] == (None if conflict else raw)
    assert ctx["row_label"] == "Tiên"
    if not conflict:
        assert u["joint_source"] == "text"


def test_passage_identity():
    d = dual.DualSource()
    d.matches["ocr"] = ("Tiền 111 12.345 23.456", "Tiền", False)
    row = dict(chunk_id="ocr", document_id="a", page=1, chunk_type="table_row")
    passage = dict(row, chunk_id="native", text_source="native", chunk_type="text", text=d.matches["ocr"][0])
    assert not list(d.links([row, dict(passage, page=2), dict(passage, document_id="b")]))
    assert not list(d.links([row, passage, dict(passage, chunk_id="other")]))


def test_skip_complete_table_and_handle_ocr_failure(monkeypatch, tmp_path):
    page = SimpleNamespace(source_words=words(50) + words(80), page=1)
    row = SimpleNamespace(values=[SimpleNamespace(period=SimpleNamespace(type="POINT_IN_TIME"))])
    calls = []
    def fail(path):
        calls.append(path)
        raise OSError("cannot render")
    monkeypatch.setattr(dual.pymupdf, "open", fail)
    d = dual.DualSource()
    for layout in (SimpleNamespace(rows=[row, row]), None):
        assert d(tmp_path, None, page, layout, 1, PipelineConfig(), tmp_path) == []
    assert calls == [tmp_path]


def test_upload_with_missing_native_table(tmp_path, monkeypatch):
    search_root = tmp_path
    if os.name == "nt" and not str(tmp_path).startswith("\\\\"):
        tmp_path = Path("\\\\?\\" + str(tmp_path))
    font = Path("C:/Windows/Fonts/arial.ttf")
    if not font.exists() or not shutil.which(ocr_settings().get("tesseract_cmd") or "tesseract"):
        pytest.skip("Requires Arial and Tesseract with Vietnamese support")
    pdf = pymupdf.open()
    page = pdf.new_page()
    page.insert_font(fontname="arial", fontfile=str(font))
    rows = [["BẢNG CÂN ĐỐI KẾ TOÁN"], ["Đơn vị tính: VND"], ["TÀI SẢN", "Mã số", "31/03/2026", "31/12/2025"]]
    for label, code in zip(["Tài sản ngắn hạn", "Tiền", "Hàng tồn kho", "Tài sản dài hạn",
                            "Tổng cộng tài sản", "Nợ phải trả", "Vốn chủ sở hữu"],
                           ["100", "111", "140", "200", "270", "300", "400"]):
        rows.append([label, code, "1.234.567", "2.345.678"])
    for i, labels in enumerate(rows):
        for x, s in zip([35, 260, 350, 460], labels):
            page.insert_text((x, 50+i*26), s, fontname="arial", fontsize=12)
    # Only the native layout failure is simulated. OCR and SG-STR run normally.
    monkeypatch.setattr(pipeline, "detect_financial_table", lambda *a, **kw: SimpleNamespace(
        rows=(), statement_type=None, regions=[], low_confidence_rows=0))
    info = ingest_pdf(tmp_path, "FPT_Q1_2026_Hopnhat.pdf", pdf.tobytes())
    pdf.close()
    for enabled in (True, False):
        result = search.search_documents(search_root, "Hàng tồn kho ngày 31/03/2026 là bao nhiêu?",
            search.RetrievalOptions(document_ids=[info.document_id], sgstr=enabled))
        u = result["units"][0]
        assert u["value"] == "1.234.567" and u["native_joint"]
        evidence = {r["chunk_id"]: r["chunk_type"] for r in result["evidence"]}
        assert evidence[u["joint_source"]] == "text"
        assert evidence[u["chunk_id"]] == "table_row"
