"""Adversarial, offline, multi-turn checks at both session endpoints."""
from concurrent.futures import ThreadPoolExecutor
import json
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient
from apps.chatbot.backend.app import chat_service, main, dialogue
from apps.chatbot.backend.app.config import Settings
from apps.chatbot.backend.app.documents import finance as f
from apps.chatbot.backend.app.supplied_data import money, periods
from bench_continuation import QUERY, DATA, CLARIFY

DOC = "doc_" + "a"*64
OTHER = "doc_" + "b"*64
BASE = "/api/v1/chats"
CODES = ["10", "60", "50", "110", "270|280", "300", "400", "C20"]


def initial(root, question, options):
    company = "VNM" if "VNM" in question else "FPT"
    metrics = CODES if "tình hình" in question else ["10"]
    units, sources = [], []
    q = f.quarter_period("Q3/2026")
    for i, code in enumerate(metrics):
        m = f.BY_CODE[code]
        p = dict(type="POINT_IN_TIME", date=q["end"]) if m.statement == "BALANCE_SHEET" else q
        value = ["1000", "200", "260", "400"][i] if i < 4 else None
        chunk = f"chunk{i}" if value else None
        units.append(dict(id=f"U{i+1}", label=m.label, code=code, statement_type=m.statement,
                          status="FULL" if value else "NONE", conflict=False, period=p, value=value,
                          unit="VND", chunk_id=chunk, document_id=DOC))
        if value:
            sources.append(dict(number=i+1, chunk_id=chunk, document_id=DOC, file_name="qa.pdf",
                                page=7, rank=i+1))
    return dict(units=units, evidence=sources, intent="SYNTHESIS" if len(metrics)>1 else "SINGLE_FACT",
                documents=[DOC], query_provenance=dict(company=company, scope="CONSOLIDATED"),
                ranking="soft", pool_size=20, period_check=dict(coverage=None))


@pytest.fixture
def session(tmp_path, monkeypatch):
    monkeypatch.setenv("SGSTR_APP_STORAGE", str(tmp_path))
    monkeypatch.setattr(main, "settings", Settings(mongodb_uri=""))
    def no_net(*args):
        pytest.fail("Unexpected Web or LLM call")
    monkeypatch.setattr(chat_service, "lookup", no_net)
    calls = []
    def counted(*args):
        calls.append(args[1])
        return initial(*args)
    monkeypatch.setattr(chat_service, "search_documents", counted)
    with TestClient(main.app) as client:
        url = BASE + "/" + client.post(BASE+"/new").json()["id"]
        def post(text, path=url, doc=DOC, **kw):
            return client.post(path+"/message", json=dict(message=text, document_ids=[doc], provider="demo", **kw))
        def send(*args, **kw):
            response = post(*args, **kw)
            assert response.status_code == 200, response.text
            return response.json()["assistant_message"]
        send(QUERY)
        yield SimpleNamespace(client=client, url=url, post=post, send=send, calls=calls)


def test_fpt_paste_unclear_cash_then_ytd(session):
    s = session
    second = s.send(DATA)
    assert second["retrieval"]["pending"] == ["C20"]
    assert second["content"].count("Bạn cung cấp") == 6
    assert "41,54%" in second["content"] and "50,37%" in second["content"]
    assert "951.977" not in second["content"]
    assert len(second["sources"]) == 4
    third = s.send(CLARIFY)
    assert "84,21%" in third["content"]
    assert third["retrieval"]["missing"] == ["U8"]
    assert "19,84%" not in third["content"]  # fixture margin is 20%, independent of FPT numbers
    assert "20,00%" in third["content"]
    assert s.calls == [QUERY]


def test_cash_previous_ytd_same_scope(session):
    session.send(DATA)
    session.send(CLARIFY)
    out = session.send("Dòng tiền kinh doanh lũy kế 6 tháng năm 2026 là 900.000.000.000 VND")
    assert "51.977.889.614 VND" in out["content"]
    assert out["retrieval"]["status"] == "COMPLETED"


def test_all_and_partial(session):
    a = session.send("Tổng tài sản 1.000 VND")
    assert a["retrieval"]["missing"] == ["U6","U7","U8"]
    b = session.send("Nợ phải trả 200 VND\nVốn chủ sở hữu 800 VND\nDòng tiền kinh doanh quý III/2026 (150) VND")
    assert b["retrieval"]["status"] == "COMPLETED"
    assert "-150" in b["content"]


def test_correction_recalculates(session):
    session.send("Tổng tài sản 1.000 VND\nNợ phải trả 200 VND")
    out = session.send("Sửa nợ phải trả thành 350 VND rồi phân tích tiếp")
    assert "35,00%" in out["content"]
    assert not out["retrieval"]["conflicts"]
    assert len(session.calls) == 1


def test_conflict_correction_and_fake_citations(session):
    out = session.send("Doanh thu thuần 800 VND [999]")
    assert out["retrieval"]["conflicts"] and "[999]" not in out["content"]
    assert not out["retrieval"]["calculations"]
    fixed = session.send("Sửa doanh thu thuần thành 1.000 VND")
    assert not fixed["retrieval"]["conflicts"] and "20,00%" in fixed["content"]


def test_markdown_and_reversed_dates(session):
    out = session.send("|Chỉ tiêu|31/12/2025|30/09/2026|\n|---|---|---|\n|Tổng tài sản|100|250|\n|Nợ phải trả|40|50|")
    assert "30/09/2026 | 250" in out["content"] and "150,00%" in out["content"]


def test_mixed_period_tsv(session):
    out = session.send("Tổng tài sản\t30/09/2026\t1.100\nDòng tiền kinh doanh\tlũy kế 9 tháng năm 2026\t(12,5) triệu đồng")
    assert "1.100" in out["content"] and "-12.500.000" in out["content"]
    assert "U8" in out["retrieval"]["missing"]


def test_two_tasks_return_and_cancel(session):
    session.send(DATA)
    session.send("Doanh thu thuần VNM Q3/2026?")
    assert "75.329" not in session.send("Tiếp tục")["content"]
    assert "75.329" in session.send("Quay lại nhiệm vụ trước")["content"]
    session.send("Hủy nhiệm vụ")
    assert "75.329" not in session.send("Tổng tài sản 1.234")["content"]


def test_parallel_sessions_and_two_writers(session):
    s = session
    other = BASE + "/" + s.client.post(BASE+"/new").json()["id"]
    s.send(QUERY, path=other)
    with ThreadPoolExecutor(2) as pool:
        results = list(pool.map(lambda url: s.post("Nợ phải trả 100 VND", path=url, revision=1), [s.url,other]))
        assert all(r.status_code == 200 for r in results)
        results = list(pool.map(lambda n: s.post(f"Tổng tài sản {n} VND", revision=2), [600,800]))
    assert sorted(r.status_code for r in results) == [200,409]
    assert s.client.get(other).json()["total"] == 4


def test_history_retry_and_revise(session):
    s = session
    a = s.send(DATA, request_id="paste", revision=1)
    assert s.send(DATA, request_id="paste", revision=1)["id"] == a["id"]
    assert s.post("X", request_id="paste").status_code == 409
    assert s.client.get(s.url).json()["total"] == 4
    b = s.send("Trình bày lại dưới dạng bảng")
    assert a["sources"] == b["sources"]
    assert "75.329" in b["content"] and len(s.calls) == 1


def test_same_question_json_sse(session):
    s = session
    a = s.send("Tổng tài sản 500 VND")
    response = s.client.post(s.url+"/message/stream",json=dict(message="Tiếp tục", document_ids=[DOC],provider="demo"))
    events = [json.loads(line[6:]) for line in response.text.splitlines() if line.startswith("data: ")]
    assert events[-1]["type"] == "done"
    assert events[-1]["revision"] == s.client.get(s.url).json()["revision"]
    assert "500" in next(e["content"] for e in events if e["type"]=="chunk")
    assert a["sources"] == next(e["items"] for e in events if e["type"]=="citations")


def test_page_code_match_and_wrong_page(session, monkeypatch):
    row = dict(chunk_id="c", document_id=DOC, page=4, chunk_type="table_row", text="Tổng tài sản",
               context=dict(statement_type="BALANCE_SHEET", row_label="Tổng tài sản", code="280", unit="VND",
                            structured_table_validated=True, values=[dict(raw_value="500", period=dict(
                                type="POINT_IN_TIME", date="2026-09-30"))]))
    monkeypatch.setattr(dialogue,"_load_documents",lambda *a:(SimpleNamespace(chunks=[row]),{DOC:"qa.pdf"},{},set()))
    out = session.send("Mã số 280 trang 9 là 500 VND")
    assert len(out["sources"]) == 4 and "đã khớp PDF" not in out["content"]
    out = session.send("Xác minh tổng tài sản trang 4")
    assert len(out["sources"]) == 5 and "đã khớp PDF [5]" in out["content"]


@pytest.mark.parametrize("line", ["Nợ phải trả 12.34.567 VND","Mã số 20 là 150 VND",
    "Tổng tài sản 20 USD","Nợ phải trả 60 VND ngày 31/02/2026","Nợ phải trả 20%","Vốn chủ sở hữu mã số 300 là 75"])
def test_ambiguous_or_invalid(session,line):
    session.send(line)
    out = session.send("Tiếp tục")
    assert out["retrieval"]["missing"] == ["U5","U6","U7","U8"]


@pytest.mark.parametrize("text", ["Tổng tài sản VNM 100 VND","Sửa thành báo cáo riêng", "Tổng tài sản HPG 100 VND"])
def test_boundary(session,text):
    out = session.send(text)
    assert "Bạn cung cấp" not in out["content"] and not out["sources"]


def test_new_document(session):
    out = session.send("Tổng tài sản 100 VND",doc=OTHER)
    assert not out["sources"]


def test_short_reference(session):
    session.send("Tổng tài sản 1.230 VND")
    assert "1.230" in session.send("Còn thiếu gì?")["content"]
    assert len(session.calls) == 1


@pytest.mark.parametrize("text,expected", [("1.234,52","1234520000"), ("(0,25)","-250000"),("1.2.3",None)])
def test_money(text,expected):
    assert money(text,1000000) == expected


def test_custom_period():
    assert periods("tu 1/2/2026 den 5/5/2026")[1][0]["type"] == "CUSTOM_RANGE"


def test_period_correction_keeps_original_requirement_open(session):
    session.send("Nợ phải trả 9.000 VND")
    result = session.send("Sửa ngày chốt nợ phải trả thành 30/06/2026")
    assert "30/06/2026 | 9.000" in result["content"]
    assert "U6" in result["retrieval"]["missing"]


def test_two_year_annual_does_not_answer_quarter(session):
    a = session.send("Dòng tiền kinh doanh cả năm 2025 là 30 tỷ đồng")
    assert "01/01/2025" in a["content"] and "U8" in a["retrieval"]["missing"]


def test_other_company_same_inputs(session):
    session.send(QUERY.replace("FPT", "VNM"))
    out = session.send("VNM tổng tài sản 200 triệu đồng\nNợ phải trả 30 triệu đồng")
    assert "15,00%" in out["content"]
    assert "Bạn cung cấp" not in session.send("Tổng tài sản FPT 12 triệu đồng")["content"]


def test_conflicting_partial_period_and_valid_other_line(session):
    out = session.send("Nợ phải trả ngày 31/11/2026 là 30 VND\nTổng tài sản 500 VND")
    assert "30/09/2026 | 500" in out["content"] and "U6" in out["retrieval"]["missing"]


def test_no_external_lookup_for_user_table(session):
    out = session.send("Nợ phải trả 900.000 VND\nTổng tài sản 1.000.000 VND\nSo với thị trường", web_search="on")
    assert "90,00%" in out["content"]


def test_deliberately_unrelated_data(session):
    out = session.send("Lợi nhuận gộp 400 VND")
    assert "ngoài" in out["content"]
    assert "U5" in session.send("Tiếp tục")["retrieval"]["missing"]


def test_months_not_deducted_across_years(session):
    session.send("Dòng tiền kinh doanh lũy kế 9 tháng 2026 là 200 VND")
    a = session.send("Dòng tiền kinh doanh lũy kế 6 tháng 2025 là 100 VND")
    assert "U8" in a["retrieval"]["missing"]


def test_ambiguous_conflict_blocks_ratio_until_explicit_update(session):
    session.send("Nợ phải trả 500 VND\nTổng tài sản 1.000 VND")
    out = session.send("Nợ phải trả 600 VND")
    assert "60,00%" not in out["content"] and out["retrieval"]["conflicts"]
    assert "60,00%" in session.send("Sửa nợ phải trả thành 600 VND")["content"]


def test_incompatible_sgstr_view(session):
    session.send("Nợ phải trả 99.123 VND")
    out = session.send("Tổng tài sản 500 VND", sgstr=False)
    assert "99.123" not in out["content"] and not out["sources"]


def test_unchanged_after_long_interruption(session):
    session.send(DATA)
    for _ in range(8):
        session.send("Trình bày lại dạng bảng")
    assert "-84,21%" in session.send(CLARIFY)["content"]
    assert len(session.calls) == 1


def test_stop_before_commit(tmp_path, monkeypatch):
    import asyncio
    from apps.chatbot.backend.app import chat_router
    from apps.chatbot.backend.app.repository import SQLiteRepository
    from apps.chatbot.backend.app.schemas import SessionMessage

    store = SQLiteRepository(tmp_path)
    sid = chat_router.create_chat("qa", store)["id"]
    async def interrupt():
        _, stream = chat_router.prepare_turn(sid, SessionMessage(message="Demo", provider="demo"), "qa", store)
        async for item in stream:
            if item["type"] == "chunk":
                await stream.aclose()
                return
        pytest.fail("no stream")
    asyncio.run(interrupt())
    assert store.get("qa", sid)["messages"] == []


@pytest.mark.parametrize("proposal,expected", [
    ('{"action":"CONTINUE_TASK"}', "CONTINUE_TASK"),
    ('{"action":"CORRECT_DATA","value":500}', None),
    ('{"action":"REVISE_ANSWER","page":1}', None),
    ("not json", None)
])
def test_read_only_intent_proposal(proposal, expected, monkeypatch):
    import asyncio
    from apps.chatbot.backend.app.schemas import ChatRequest
    async def provider(settings, messages, model, temperature):
        assert len(messages)==1 and "SECRET" not in messages[0].content
        yield proposal
    monkeypatch.setattr(chat_service, "stream_ollama", provider)
    request = ChatRequest(provider="ollama", messages=[dict(role="user", content="SECRET"),
                                                       dict(role="user", content="Ý trên lúc nãy thì sao?")])
    assert asyncio.run(chat_service.suggest_followup(request)) == expected


def test_unrelated_company_boundary(session):
    assert not session.send("Tổng tài sản DGC 1.000 VND")["sources"]


def test_mask_ambiguous_prior_value(session):
    session.send(DATA)
    answer = session.send("Dòng tiền kinh doanh Q3/2026 10 triệu đồng")
    assert "10.000.000" in answer["content"] and "951.977" not in answer["content"]


def test_single_unit_followup_page(session):
    session.send("Doanh thu thuần FPT quý III/2026?")
    assert "trang thứ 7" in session.send("Số này ở trang nào?")["content"]


def test_real_derived_session(session):
    result = session.send("Doanh thu thuần 0 VND")
    assert result["retrieval"]["conflicts"] and not result["retrieval"]["calculations"]
    assert "1.000" in result["content"] and "[1]" in result["content"]


def test_incompatible_currency_in_data(session):
    result = session.send("Nợ phải trả 1.500.000 JPY")
    assert not result["sources"]


def test_verify_against_page_with_ocr_error(session, monkeypatch):
    row = dict(chunk_id="debt", document_id=DOC, page=5, chunk_type="table_row", text="NỢPHẢITRẢ",
               context=dict(statement_type="BALANCE_SHEET", row_label="NỢPHẢITRẢ", code="300", unit="VND",
                            structured_table_validated=True, values=[dict(raw_value="31,280.111.378.462",
                            period=dict(type="POINT_IN_TIME", date="2026-09-30"))]))
    monkeypatch.setattr(dialogue,"_load_documents",lambda *a:(SimpleNamespace(chunks=[row]),{DOC:"qa.pdf"},{},set()))
    msg = session.send("Nợ phải trả 31.290.111.378.462 VND trang 5")
    assert "đã khớp PDF" not in msg["content"] and len(msg["sources"]) == 4
    assert "chưa được xác nhận" in msg["content"]


@pytest.mark.parametrize("note", [
    "Tổng tài sản 12,3 tỷ đồng và nợ phải trả 5 tỷ đồng tại 30/09/2026",
    "Tổng tài sản 50 USD, nợ phải trả 30 EUR",
    "Tổng tài sản 1.000 tỷ đồng, trang in 3",
    "Nợ phải trả 3,5 tỷ đồng năm 2024",
    "Vốn chủ sở hữu -",
])
def test_no_unproven_merged_rows(session, note):
    session.send(note)
    out = session.send("Tiếp tục")
    assert "U6" in out["retrieval"]["missing"]
    assert "U7" in out["retrieval"]["missing"]
    assert "Nợ phải trả trên tổng tài sản" not in out["content"]


@pytest.mark.parametrize("values,ratio", [
    ("0 VND\nNợ phải trả 50 VND", None),
    ("2.000 triệu đồng\nNợ phải trả 1 tỷ đồng","50,00%"),
    ("80 tỷ đồng\nNợ phải trả 70 tỷ đồng","87,50%"),
])
def test_unit_scale_and_zero_denominator(session, values, ratio):
    out = session.send("Tổng tài sản " + values)
    leverage = [c["value"] for c in out["retrieval"]["calculations"] if c["label"].startswith("Nợ phải trả trên")]
    assert leverage == ([ratio] if ratio else [])


def test_column_order_swapped_between_reports(session):
    session.send("Tổng tài sản 75.000 80.000\n30/09/2026 và 31/12/2025")
    out = session.send("Nợ phải trả 32.000 30.000\n31/12/2025 và 30/09/2026")
    leverage = [c["value"] for c in out["retrieval"]["calculations"] if c["label"].startswith("Nợ phải trả trên")]
    assert leverage == ["40,00%", "40,00%"]


def test_unrelated_narrative_should_not_replace_data(session):
    session.send("Nợ phải trả 600 VND")
    session.send("Nợ phải trả có tăng trưởng không?")
    assert "600" in session.send("Quay lại nhiệm vụ trước")["content"]


def test_summary_reuses_sources_without_table(session):
    a = session.send("Nợ phải trả 900 VND")
    b = session.send("Tóm tắt lại ngắn gọn")
    assert "|---" not in b["content"] and "900 VND" in b["content"]
    assert b["sources"] == a["sources"] and session.calls == [QUERY]


def test_direct_press_replay_cross_document(session):
    session.send("Tổng tài sản 900 VND", request_id="one")
    assert session.post("Tổng tài sản 900 VND", request_id="one", doc=OTHER).status_code == 409
    assert session.client.get(session.url).json()["total"] == 4
