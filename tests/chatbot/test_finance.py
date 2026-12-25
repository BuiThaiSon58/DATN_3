"""Financial semantics, conversation boundaries and answer validation."""
from decimal import Decimal

import pytest

pytest.importorskip("fastapi")
from apps.chatbot.backend.app import conversation, verification
from apps.chatbot.backend.app.documents import finance as f
from apps.chatbot.backend.app.documents.report_info import report_info
from apps.chatbot.backend.app.schemas import ChatMessage
from apps.chatbot.backend.app.web_search import check_benchmark, route
from apps.chatbot.backend.app.providers import ProviderError
from run_questions import CORPUS, ROOT, RetrievalOptions, loader, read, search


@pytest.fixture(scope="module")
def corpus():
    if not CORPUS.exists():
        pytest.skip("Generate the SG-STR corpus before running corpus checks")
    return read(CORPUS)


def ask(rows, question, **kwargs):
    with loader(rows):
        return search.search_documents(ROOT, question, RetrievalOptions(**kwargs))


def test_parent_geometry():
    from apps.chatbot.backend.app.documents.quarter_headers import restore
    years = ["2026", "2025"] * 2
    ctx = dict(column_headers=years, values=[
        dict(period=dict(type="YEAR", label=y), child_header_bbox=dict(
            left=i*100, right=i*100+20, top=100, bottom=115)) for i,y in enumerate(years)])
    words = [dict(text=t, left=x, top=73, height=14, width=16, confidence=90)
             for t,x in zip(["Quý","III","Lity","kế"], [40,60,240,260])]
    assert not restore(ctx, words[:2])
    periods = restore(ctx, words)["evidence_periods"]
    assert [p["start"] for p in periods] == ["2026-07-01","2025-07-01","2026-01-01","2025-01-01"]
    assert ctx["values"][0]["period"]["type"] == "YEAR"


def test_growth_and_margin(corpus):
    r = ask(corpus, "LNST và doanh thu thuần FPT riêng Q2-2026 tăng bao nhiêu phần trăm so với cùng kỳ?")
    assert len(r["units"]) == 4
    assert [c["value"] for c in r["calculations"]] == ["-12,89%", "8,04%"]
    r = ask(corpus, "Biên lợi nhuận sau thuế FPT riêng quý 2 2026?")
    assert r["calculations"][0]["value"] == "684,48%"
    r = ask(corpus, "Doanh thu thuần FPT riêng lũy kế Q2/2026?")
    assert r["units"][0]["value"] == "353.635.237.146"


def test_two_documents_and_comparative_column(corpus):
    docs = [r for r in corpus if r["document_id"].startswith("FPT_") and "Hopnhat" in r["document_id"]]
    r = ask(docs, "So sánh doanh thu thuần FPT Q1/2026 và Q2/2025")
    assert len(r["documents"]) == 2
    assert len(r["units"]) == 2
    r = ask(docs, "LNST FPT Q1/2025?")
    assert r["units"][0]["value"] == "2.595.557.480.309"
    assert ask(docs, "LNST theo BCTC FPT Q1/2025?")["notice"]
    one = [r for r in docs if "Q1_2026" in r["document_id"]]
    mismatch = ask(one, "Doanh thu thuần của công ty mẹ FPT trong quý I/2026 là bao nhiêu?")
    assert "công ty mẹ" in mismatch["notice"] and "hợp nhất" in mismatch["notice"]
    assert not mismatch["evidence"]


def test_verified_inventory(corpus):
    r = ask(corpus, "Hàng tồn kho FPT Q1/2026 tăng bao nhiêu phần trăm từ ngày 31/12/2025 đến ngày 31/03/2026?")
    assert all(u["relation"]["matches"] for u in r["units"])
    matrix = r["unit_support"]
    for u in r["units"]:
        labels = matrix["units"][u["id"]]["labels"]
        assert len(labels) == len(matrix["chunks"])
        assert labels[matrix["chunks"].index(u["chunk_id"])] == "FULL"
        assert "NONE" in labels
    assert r["calculations"][0]["value"] == "-50,11%"
    assert ask(corpus, "FPT còn bao nhiêu tiền?")["notice"]


def test_alias_is_not_revenue(corpus):
    result = ask(corpus, "Lãi gộp FPT hợp nhất quý 1/2026 là bao nhiêu?")
    assert result["units"][0]["value"] == "4.244.889.890.688"
    wrong = {"number": 1, "excerpt": "Doanh thu hợp nhất đạt 12.480 tỷ đồng", "page": 8}
    assert verification.verify_paragraph("Lãi gộp là 12.480 tỷ đồng [1].", [wrong]) is None


def test_all_answer_cases_and_citation_format(corpus):
    import asyncio
    import json
    import re
    from run_questions import HERE, ChatRequest, chat_service

    async def render(question):
        req = ChatRequest(provider="demo", document_ids=["doc_" + "a"*64],
                          messages=[{"role": "user", "content": question}])
        return [e async for e in chat_service.answer(req)]

    for key, report, question, page, *expected in json.loads((HERE / "questions.json").read_text("utf8")):
        subset = [r for r in corpus if r["document_id"].startswith("FPT_Baocaotaichinh_" + report)]
        with loader(subset):
            result = asyncio.run(render(question))
        sources = next(e["items"] for e in result if e["type"] == "citations")
        lines = [e["content"] for e in result if e["type"] == "chunk"]
        if not expected:
            assert not sources and "Không có báo cáo" in lines[0], key
            continue
        assert len(lines) == len(expected), key
        for line, value in zip(lines, expected):
            assert value in line.replace(".", "").replace("(", "-").replace(")", ""), key
            citation = re.search(r"\[(\d+)\]", line)
            assert citation and sources[int(citation[1])-1]["page"] == page, key
            assert "mâu thuẫn" not in line and "chưa" not in line.lower(), key


def test_zero_denominator_and_scale():
    units = [dict(code="10", label="Doanh thu thuần", value="0", unit="VND", conflict=False,
                  document_id="a", chunk_id="1", period=f.quarter_period("Q1/2025"))]
    units.append(dict(units[0], value="2", unit="triệu đồng", period=f.quarter_period("Q1/2026")))
    assert f.computations("tang truong", units)[0]["value"] is None
    assert f.computations("chenh lech", units)[0]["value"] == "2.000.000 VND"
    assert f.amount("(1.234)", "tỷ đồng") == Decimal("-1234000000000")
    assert f.amount("5.826.559.710740", "VND") is None


def row(code, value, page=1):
    labels = {"140": "Hàng tồn kho", "141": "Hàng tồn kho", "142": "Dự phòng giảm giá hàng tồn kho"}
    return {"chunk_id": code, "chunk_type": "table_row", "document_id": "FPT", "source_location": {"page": page},
            "context": {"statement_type": "BALANCE_SHEET", "code": code, "table_title": "Balance sheet",
                        "row_label": labels[code], "column_headers": ["31/03/2026"], "unit": "VND",
                        "unit_scope": "TABLE", "structured_table_validated": True,
                        "values": [{"raw_value": value, "period": POINT}]}}


POINT = {"type": "POINT_IN_TIME", "date": "2026-03-31"}


def test_joint_requires_same_table_and_column():
    a, b = row("140", "9"), row("141", "10")
    a["context"]["values"][0]["period"] = None
    a["context"]["unit"] = None
    assert f.resolve([a, b], f.BY_CODE["140"], POINT, {})[1]["joint_source"] == "141"
    unit = f.resolve([a, b], f.BY_CODE["140"], POINT, {})[1]
    f.annotate(unit)
    group = f.support_matrix([a, b], [dict(unit, id="U1")], {})["units"]["U1"]
    assert unit["status"] == "FULL" and group["labels"] == ["PARTIAL", "PARTIAL"]
    assert group["partial"]["0"]["potential_joint_with"] == ["141"]
    b["context"]["column_headers"] = ["31/12/2025"]
    assert not f.resolve([a, b], f.BY_CODE["140"], POINT, {})[1]["value"]
    assert not f.resolve([a, row("141", "10", 2)], f.BY_CODE["140"], POINT, {})[1]["value"]


def test_formula_rejects_incompatible_operands():
    rows = [row("140", "9"), row("141", "10"), row("142", "(1)")]
    assert f.verify_relation(rows, "140", POINT)["matches"]
    rows[0]["context"]["values"][0]["raw_value"] = "11"
    assert not f.verify_relation(rows, "140", POINT)["matches"]
    rows[2]["context"]["code"] = "149"
    assert f.verify_relation(rows, "140", POINT) is None
    rows[2] = row("142", "(1)", 2)
    assert f.verify_relation(rows, "140", POINT) is None
    rows[2] = row("142", "(1)")
    rows[2]["context"]["values"][0]["period"] = dict(POINT, date="2025-12-31")
    assert f.verify_relation(rows, "140", POINT) is None


def test_quarter_ocr_requires_independent_statement_headers():
    name = "HPG_Baocaotaichinh_Q3_2026_Congtyme.pdf"
    rows = [{"page": i, "context": {}, "text": text} for i, text in enumerate([
        "Báo cáo tài chính riêng QUÝ II/2026",
        "T4i ngdy 30 thing 09 nim 2026",
        "T4i ngiy 30 thring 09 n5m 2026",
    ], 1)]
    assert report_info(name, rows)["period"] == "2026-Q3"
    assert report_info(name, rows[:2] + [rows[1]])["period"] == "2026-Q2"
    rows[2]["text"] = "Tại ngày 30 tháng 06 năm 2026"
    assert report_info(name, rows)["period"] == "2026-Q2"


def test_metadata_prefers_verified_fields():
    info = report_info("HPG_Baocaotaichinh_Q1_2025_Congtyme.pdf", [
        {"page": 1, "document_metadata": {"company": "FPT"}, "context": {},
         "text": "Báo cáo tài chính hợp nhất quý 2/2026"}])
    assert info["company"] == "FPT" and info["scope"] == "CONSOLIDATED"
    assert info["period"] == "2026-Q2" and info["origins"]["period"] == "cover"


@pytest.mark.parametrize("text", [
    "Số tiền 100 VND [1].", "Số tiền 500 tỷ đồng [1].", "Số tiền 500 VND [3].",
    "Số tiền (500) VND [1].", "Số tiền 500 VND [1]. Tuy nhiên chưa thể xác định.",
    "Số tiền là 500 VND.", "Số tiền 500 VND ngày 31/12/2025 [1].",
])
def test_bad_claims(text):
    source = {"number": 1, "excerpt": "Số tiền 500 VND", "page": 2}
    assert verification.verify_paragraph(text, [source]) is None


def test_external_benchmark_checks():
    assert route("Chỉ sử dụng PDF của FPT", "on", ["doc"]) == (False, True)
    query = "So sánh biên lợi nhuận gộp FPT Q3/2026 với trung bình ngành"
    answer = "Biên lợi nhuận gộp trung bình ngành phần mềm quý III/2026 là 21% [W1]."
    check_benchmark(query, answer)
    for replacement in (answer.replace("III", "II"), answer.replace("gộp", "ròng"),
                        answer.replace("quý", "lũy kế quý"), answer + " FPT cao hơn ngành."):
        with pytest.raises(ProviderError):
            check_benchmark(query, replacement)


def test_check_period_and_metric_on_the_same_value():
    src = dict(number=1, excerpt="Doanh thu thuần 500 VND 600 VND", row_label="Doanh thu thuần",
               code="10", unit="VND", values=[
                   dict(raw_value="500", period=f.quarter_period("Q1/2025")),
                   dict(raw_value="600", period=f.quarter_period("Q1/2026"))])
    profit = dict(src, number=2, row_label="Lợi nhuận sau thuế", code="60",
                  values=[dict(raw_value="500", period=f.quarter_period("Q1/2026"))])
    text = "Doanh thu thuần quý 1/2026 đạt 600 VND [1] [2]."
    assert verification.verify_paragraph(text, [src, profit]) == text
    assert not verification.verify_paragraph(text.replace("600", "500"), [src, profit])
    assert not verification.verify_paragraph(text.replace("2026", "2025"), [src, profit])


def test_rewrite_and_plan():
    messages = [ChatMessage(role="user", content="Doanh thu thuần FPT Q1/2026?"),
                ChatMessage(role="assistant", content="Fake 9999"),
                ChatMessage(role="user", content="Còn quý trước?")]
    rewritten = conversation.rewrite(messages)
    assert "Q4/2025" in rewritten and "9999" not in rewritten and "FPT" in rewritten
    assert not conversation.validate_plan('{"intent":"SINGLE_FACT","terms":{"lãi gộp":"10"}}', "lãi gộp")
    assert conversation.validate_plan('{"intent":"SINGLE_FACT","terms":{"lãi gộp":"20"}}', "lãi gộp")
    assert not route("Chi phí thuế TNDN hiện hành Q2 năm 2026", "auto", True)[0]
