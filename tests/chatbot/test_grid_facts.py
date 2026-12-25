from apps.chatbot.backend.app.documents.grid_facts import extract

HEADER = """Báo cáo tình hình tài chính hợp nhất
Đơn vị tính: VND
Tại ngày 31/03/2026 01/01/2026
"""
ROW = "Tiền và các khoản tương đương tiền 110 123.456.789 111.111.111"


def test_column_and_amount():
    assert list(extract(HEADER + ROW))[0][:3] == ("110", "2026-03-31", "123.456.789")
    assert not list(extract(HEADER + ROW.replace("123", "§23")))
    assert not list(extract(HEADER + ROW.replace("123.", "-123.")))


def test_no_scope_date_or_scale_guess():
    for old, new in [("hợp nhất", "riêng"), ("VND", "triệu VND"), ("31/03/2026", "31/12/2024")]:
        assert not list(extract(HEADER.replace(old, new) + ROW))


def test_timeout_fallback(monkeypatch):
    import asyncio
    from apps.chatbot.backend.app import chat_service
    from apps.chatbot.backend.app.schemas import ChatRequest

    async def slow(*args):
        raise TimeoutError()
        yield ""

    result = dict(evidence=[dict(number=1, chunk_id="x", file_name="a.pdf", page=1,
                                 excerpt="Thông tin", values=[], unit=None, code=None, row_label=None,
                                 provenance={}, sgstr_applied=False, document_id="doc_"+"a"*64,
                                 url="/a", location_only=False, chunk_type="text")],
                  units=[], query_provenance={"evidence_periods": []}, period_check={"coverage": None},
                  ranking="soft", sgstr=True, top_k=5, pool_size=1, checked_depths=[1])
    monkeypatch.setattr(chat_service, "search_documents", lambda *args: result)
    monkeypatch.setattr(chat_service, "stream_ollama", slow)
    req = ChatRequest(provider="ollama", web_search="off", document_ids=["doc_"+"a"*64],
                      messages=[dict(role="user", content="Giải thích chính sách kế toán")])

    async def run():
        return [e async for e in chat_service.answer(req)]

    assert any(e.get("stage") == "fallback" for e in asyncio.run(run()))
