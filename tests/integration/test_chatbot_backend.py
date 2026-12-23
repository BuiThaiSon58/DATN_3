import json

import pytest

pytest.importorskip("fastapi")
pytest.importorskip("pydantic_settings")
pytest.importorskip("httpx")
pytest.importorskip("multipart")

from fastapi.testclient import TestClient

from apps.chatbot.backend.app import chat_service
from apps.chatbot.backend.app.config import Settings
from apps.chatbot.backend.app.documents import chunking
from apps.chatbot.backend.app.main import app
from apps.chatbot.backend.app.providers import ProviderError
from apps.chatbot.backend.app.repository import SQLiteRepository
from src.geometry.parsing.pdf_parser import select_page_text
from src.geometry.schemas.models import PipelineConfig
from src.retrieval.search import save_index
from src.schemas.models import OCRPageResult
from src.sgstr.integration import sha256, write_json
from src.utils.io import write_jsonl


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("SGSTR_APP_STORAGE", str(tmp_path))
    with TestClient(app) as http:
        yield http


def table(root, letter="a"):
    doc = "doc_" + letter * 64
    folder = root / "documents" / doc
    (folder / "chunks").mkdir(parents=True)
    (folder / "sgstr").mkdir()
    write_json(folder / "document.json", {
        "document_id": doc, "title": letter, "file_name": letter + ".pdf", "file_type": "pdf",
        "file_size": 500, "status": "ready", "created_at": "2026-01-01T00:00:00Z",
        "chunk_count": 1, "reconciled_rows": 1,
    })
    chunk = doc + "_row"
    row = {
        "document_id": doc, "chunk_id": chunk, "chunk_type": "table_row",
        "page": 5, "text": "Tiền cuối kỳ 500", "document_metadata": {"company": "FPT"},
    }
    for name, date in (("clean", "2025-01-01"), ("sgstr_on", "2025-12-31")):
        period = {"type": "POINT_IN_TIME", "date": date}
        row["context"] = {"unit": "VND", "evidence_periods": [period],
                          "values": [{"raw_value": "500", "period": period}]}
        write_jsonl(folder / "chunks" / f"chunks_{name}.jsonl", [row])
    write_json(folder / "sgstr/input_manifest.json", {"chunks_sha256": sha256(folder / "chunks/chunks_clean.jsonl")})
    write_jsonl(folder / "sgstr_overlay_audit.jsonl", [{"chunk_id": chunk, "applied": True}])
    save_index(folder / "chunks/chunks_sgstr_on.jsonl", folder / "index")
    return doc


def parse_events(response):
    return [json.loads(line[6:]) for line in response.text.splitlines() if line.startswith("data: ")]


@pytest.mark.parametrize("provider", ["openai", "gemini"])
def test_web_lookup_only_sends_current_question(client, monkeypatch, provider):
    import httpx
    question = "Những chỉ tiêu nào trong báo cáo tài chính liên quan đến tình hình hoạt động của doanh nghiệp?"
    monkeypatch.setattr(chat_service, "get_settings", lambda: Settings(
        openai_api_key="test-key", gemini_api_key="test-key"))
    calls = []

    async def post(self, url, *, json, headers):
        calls.append(json)
        text = "Doanh thu"
        link = "https://example.org/source"
        if provider == "openai":
            data = {"output": [{"type": "message", "content": [{"type": "output_text", "text": text,
                    "annotations": [{"type": "url_citation", "url": link, "title": "Source"}]}]}]}
        else:
            data = {"candidates": [{"content": {"parts": [{"text": text}]}, "groundingMetadata": {
                "groundingChunks": [{"web": {"uri": link, "title": "Source"}}],
                "groundingSupports": [{"segment": {"endIndex": len(text)}, "groundingChunkIndices": [0]}]}}]}
        return httpx.Response(200, json=data)

    monkeypatch.setattr(httpx.AsyncClient, "post", post)
    events = parse_events(client.post("/api/chat/stream", json={
        "provider": provider, "web_search": "auto", "document_ids": ["doc_" + "f" * 64],
        "messages": [{"role": "assistant", "content": "PRIVATE_HISTORY"}, {"role": "user", "content": question}],
    }))
    assert len(calls) == 1 and "PRIVATE_HISTORY" not in str(calls[0])
    assert any(e["type"] == "web_sources" and e["items"][0]["title"] == "Source" for e in events)
    assert any(e["type"] == "chunk" and "[W1]" in e["content"] for e in events)


def test_web_routing_and_untrusted_links():
    from apps.chatbot.backend.app.web_search import route, _source
    assert route("Trung bình ngành hiện nay", "off", True) == (False, True)
    assert route("Lợi nhuận FPT quý 3", "auto", True) == (False, True)
    assert route("Lợi nhuận FPT quý 3", "on", True) == (True, True)
    assert route("So sánh FPT với trung bình ngành", "auto", True) == (True, True)
    assert _source("javascript:alert(1)", "source") is None


def test_missing_web_citations(client, monkeypatch):
    import httpx
    monkeypatch.setattr(chat_service, "get_settings", lambda: Settings(openai_api_key="test-key"))

    async def post(*args, **kwargs):
        return httpx.Response(200, json={"output": [{"type": "message", "content": [
            {"type": "output_text", "text": "UNVERIFIED"}]}]})

    monkeypatch.setattr(httpx.AsyncClient, "post", post)
    events = parse_events(client.post("/api/chat/stream", json={
        "provider": "openai", "web_search": "on", "messages": [{"role": "user", "content": "ROA là gì?"}],
    }))
    assert "UNVERIFIED" not in str(events)
    assert any(e["type"] == "chunk" and "trích dẫn web" in e["content"] for e in events)


def test_chat_answers_supported_indicator_and_locates_other_page(client, tmp_path):
    doc = table(tmp_path)
    folder = tmp_path / "documents" / doc
    rows = []
    for number, label, page, start, value in [
        (1, "Doanh thu thuần", 7, "2026-07-01", "500"),
        (2, "Lợi nhuận sau thuế", 8, "2026-01-01", "100"),
    ]:
        period = {"type": "RANGE", "start": start, "end": "2026-09-30"}
        rows.append({
            "document_id": doc, "chunk_id": f"{doc}_{number}", "chunk_type": "table_row",
            "page": page, "text": f"{label} {value}", "document_metadata": {"company": "FPT"},
            "context": {"row_label": label, "unit": "VND", "evidence_periods": [period],
                        "values": [{"raw_value": value, "period": period}]},
        })
    path = folder / "chunks/chunks_sgstr_on.jsonl"
    write_jsonl(path, rows)
    updated_index = save_index(path, folder / "updated-index")
    updated_index.replace(folder / "index/index.json")
    response = client.post("/api/chat/stream", json={
        "provider": "demo", "ranking": "bm25", "document_ids": [doc],
        "messages": [{"role": "user", "content": "Doanh thu thuần và lợi nhuận sau thuế của FPT quý 3 2026 là bao nhiêu?"}],
    })
    events = parse_events(response)
    answer = "".join(event["content"] for event in events if event["type"] == "chunk")
    assert "500 VND [1]" in answer.replace("**", "")
    assert "trang thứ 8 trong tệp PDF" in answer
    assert "100 VND" not in answer
    assert [item["page"] for event in events if event["type"] == "citations" for item in event["items"]] == [7, 8]


def test_quarter_commentary_and_page_hint_across_reports(tmp_path, client):
    docs = []
    for letter, quarter in [("a", 2), ("b", 3)]:
        doc = table(tmp_path, letter)
        docs.append(doc)
        folder = tmp_path / "documents" / doc
        path = folder / "document.json"
        info = json.loads(path.read_text(encoding="utf8"))
        info["file_name"] = f"FPT_Baocaotaichinh_Q{quarter}_2026_Hopnhat.pdf"
        write_json(path, info)
        rows = [{"document_id": doc, "chunk_id": doc + str(page), "page": page,
                 "chunk_type": "text", "context": {}, "text": text} for page, text in [
            (7, "Giá vốn, lợi nhuận gộp, chi phí tài chính, lợi nhuận thuần, thu nhập khác"),
            (9, "Trong quý 3 năm 2026, FPT có doanh thu hợp nhất đạt 13.754 tỷ đồng và "
                "lợi nhuận sau thuế đạt 2.729 tỷ đồng. Lũy kế 9 tháng đạt 7.776 tỷ đồng."),
        ]]
        path = folder / "chunks/chunks_sgstr_on.jsonl"
        write_jsonl(path, rows)
        save_index(path, folder / "updated").replace(folder / "index/index.json")
    response = client.post("/api/chat/stream", json={
        "provider": "demo", "document_ids": docs,
        "messages": [{"role": "user", "content":
                      "Doanh thu thuần và lợi nhuận sau thuế của công ty FPT trong báo cáo tài chính Q3-2026 như thế nào?"}],
    })
    events = parse_events(response)
    answer = "".join(e["content"] for e in events if e["type"] == "chunk")
    assert "2.729 tỷ đồng" in answer and "13.754" not in answer and "7.776" not in answer
    assert "có thể" in answer and "trang thứ 7 trong tệp PDF" in answer
    sources = next(e["items"] for e in events if e["type"] == "citations")
    assert [s["page"] for s in sources] == [7, 9]
    assert sources[0]["location_only"] and not sources[0]["values"]
    assert all(s["document_id"] == docs[1] for s in sources)


def test_income_page_hints_on_reviewed_corpus():
    from pathlib import Path
    from apps.chatbot.backend.app.documents.search import _income_pages
    from src.utils.io import read_jsonl

    corpus = Path(__file__).resolve().parents[2] / "data/chunks/chunks.jsonl"
    if not corpus.exists():
        pytest.skip("Local OCR corpus unavailable")
    rows = list(read_jsonl(corpus))
    for prefix, first, last in [
        ("FPT_Q1_2026", 7, 7), ("FPT_Q2_2025", 8, 8), ("FPT_Q2_2026", 6, 6),
        ("HPG_Q2_2025", 5, 5), ("HPG_Q2_2026", 6, 6), ("VNM_Q1_2025", 10, 10),
        ("VNM_Q2_2025", 10, 11), ("VNM_Q2_2026", 11, 12),
    ]:
        doc = prefix.replace("_", "_Baocaotaichinh_", 1)
        hints = _income_pages([r for r in rows if r["document_id"].startswith(doc)])
        assert hints["Doanh thu thuần"][0]["page"] == first
        assert hints["Lợi nhuận sau thuế"][0]["page"] == last


def test_adaptive_metric_window():
    from apps.chatbot.backend.app.documents.search import _select_sources, _requested_metrics

    period = {"type": "RANGE", "start": "2026-07-01", "end": "2026-09-30"}
    metrics = _requested_metrics("Doanh thu thuần và lợi nhuận sau thuế")

    def row(i, label, amount):
        return {"chunk_id": str(i), "base_score": 1, "chunk_type": "table_row",
                "source_location": {"page": i}, "text": label,
                "context": {"row_label": label, "unit": "VND",
                            "values": [{"raw_value": amount, "period": period}]}}

    rows = [row(i, "Khác", "123") for i in range(30)]
    def select():
        return _select_sources(rows, metrics, {"evidence_periods": [period]}, False, 5, True)

    rows[0] = row(1, metrics[0].label, "500")
    assert select()[2] == [5, 10, 15, 20, 25, 30]
    rows[7] = row(8, metrics[1].label, "100")
    sources, units, steps = select()
    assert steps == [5, 10] and len(sources) == 2
    assert [unit["value"] for unit in units] == ["500", "100"]
    rows[1] = row(2, metrics[1].label, "100")
    assert select()[2] == [5]
    rows[29] = row(30, metrics[1].label, "200")
    assert select()[1][1]["value"] is None


def test_rq_views_and_period_mapping(client, tmp_path):
    doc = table(tmp_path)
    body = dict(document_ids=[doc, doc], question="Tiền FPT ngày 31/12/2025")

    def search(**kwargs):
        response = client.post("/api/retrieval/search", json={**body, **kwargs})
        assert response.status_code == 200, response.text
        return response.json()

    assert not search(ranking="hard", sgstr=False)["evidence"]
    on = search(ranking="hard")
    assert on["evidence"][0]["field_matches"] == {"company": 1, "evidence_periods": 1}
    assert on["period_check"]["coverage"] == 1
    assert on["pool_size"] == 1
    off = search(sgstr=False)
    assert off["period_check"]["coverage"] == 0
    assert off["evidence"][0]["base_score"] == on["evidence"][0]["base_score"]
    assert not off["evidence"][0]["sgstr_applied"]
    assert off["evidence"][0]["values"][0]["period"]["date"] == "2025-01-01"
    assert not search(question="xyzxyz")["evidence"]
    other = table(tmp_path, "b")
    multi = search(document_ids=[other, doc], ranking="bm25", question="Tiền 31/12/2025 và 01/01/2025")
    assert multi["period_check"]["coverage"] == 0.5
    assert {r["document_id"] for r in multi["evidence"]} == {doc, other}
    path = tmp_path / "documents" / doc / "chunks/chunks_clean.jsonl"
    path.write_text("[]")
    assert client.post("/api/retrieval/search", json={**body, "sgstr": False}).status_code == 409


def test_sgstr_comparison_preserves_columns_and_checks_original(client, tmp_path):
    doc = table(tmp_path)
    path = f"/api/documents/{doc}/sgstr"
    row = client.get(path).raise_for_status().json()[0]
    assert row["page"] == 5 and row["applied"]
    column = row["columns"][0]
    assert column["value_index"] == 0 and column["raw_value"] == "500" and column["changed"]
    assert column["before"]["date"] == "2025-01-01"
    assert column["after"]["date"] == "2025-12-31"
    (tmp_path / "documents" / doc / "chunks/chunks_clean.jsonl").write_text("[]")
    assert client.get(path).status_code == 409


def test_demo_filters_quarter_and_keeps_original_dates_when_disabled():
    def interval(start, end):
        return {"type": "RANGE", "start": start, "end": end}

    quarter = interval("2026-04-01", "2026-06-30")
    evidence = [{"row_label": "Doanh thu", "unit": "VND", "values": [
        {"raw_value": "100", "period": quarter},
        {"raw_value": "300", "period": interval("2026-01-01", "2026-06-30")},
    ]}]
    result = chat_service.demo_evidence(evidence, [quarter])
    assert "100 VND" in result and "300 VND" not in result
    for value in evidence[0]["values"]:
        value["period"] = interval("2026-01-01", "2026-12-31")
    result = chat_service.demo_evidence(evidence, [quarter])
    assert "Chưa thể xác định" in result and result.count("2026-12-31") == 2


def test_history_stream_and_isolation(client, tmp_path, monkeypatch):
    doc = table(tmp_path)
    api = "/api/v1/chats"
    session = client.post(api + "/new").json()["id"]
    url = f"{api}/{session}"
    body = {"provider": "demo", "document_ids": [doc], "message": "Tiền FPT ngày 31/12/2025"}
    first = client.post(url + "/message", json=body).json()
    assert "2025-12-31" in first["assistant_message"]["content"]
    assert first["assistant_message"]["sources"][0]["page"] == 5
    assert client.get(api).json()[0]["message_count"] == 2
    assert client.patch(url + "/title", params={"new_title": "FPT"}).json()["title"] == "FPT"

    async def mock_llm(settings, messages, model, temperature):
        assert temperature == 0
        # The resolved question and fresh evidence replace prior assistant claims.
        assert [m.role for m in messages] == ["system", "user"]
        assert "2025-12-31" in messages[-1].content
        yield "Tiền cuối kỳ 500 [số 1].\n\n"
        yield "Nguồn PDF [1]."

    monkeypatch.setattr(chat_service, "stream_ollama", mock_llm)
    response = client.post(url + "/message/stream", json={**body, "provider": "ollama", "temperature": 0})
    events = parse_events(response)
    assert events[-1]["type"] == "done" and events[-1]["chunk_count"] == 2
    timing = events[-1]["timing"]
    assert 0 <= timing["first_content_ms"] <= timing["generation_ms"]
    assert client.get(url).json()["messages"][-1]["content"] == "Tiền cuối kỳ 500 [1].\n\nNguồn PDF [1]."

    async def broken(*args):
        yield "incomplete"
        raise ProviderError("lỗi kết nối")

    monkeypatch.setattr(chat_service, "stream_ollama", broken)
    failure = client.post(url + "/message/stream", json={**body, "provider": "ollama"})
    assert parse_events(failure)[-1]["type"] == "error"
    assert client.get(url).json()["total"] == 4
    other = TestClient(app)
    assert other.get(api).json() == []
    assert other.get(url).status_code == other.delete(url).status_code == 404
    assert client.delete(url).status_code == 204
    assert client.get(api).json() == []


def test_document_references_and_validation(client):
    url = "/api/documents"
    doc = client.post(url + "/upload", files={"file": ("notes.txt", b"abc")}).json()
    assert client.get(url).json() == [doc]
    item = f"{url}/{doc['document_id']}"
    assert client.get(item).json()["status"] == "pending"
    assert TestClient(app).get(item).status_code == 404
    assert client.delete(item).status_code == 204
    assert not client.get(url).json()
    body = {"question": "test", "document_ids": ["doc_" + "f" * 64]}
    assert client.post("/api/retrieval/search", json=body).status_code == 404
    for overrides in ({"document_ids": ["../abc"]}, {"ranking": "hybrid"}, {"top_k": 31}, {"question": " "}):
        assert client.post("/api/retrieval/search", json={**body, **overrides}).status_code == 422


def test_background_upload_survives_refresh(client, monkeypatch):
    from threading import Event
    from apps.chatbot.backend.app.documents import jobs

    started, release = Event(), Event()
    original = jobs.ingest_pdf

    def pause(root, name, content):
        started.set()
        assert release.wait(10)
        return original(root, name, content)

    monkeypatch.setattr(jobs, "ingest_pdf", pause)
    url = "/api/documents"
    with chunking.pymupdf.open() as pdf:
        page = pdf.new_page()
        page.insert_text((50, 100), "Cash equivalent balance was 500000 at the end of the financial year.")
        page.insert_text((50, 130), "Annual financial statements for shareholders and independent auditors.")
        files = {"file": ("report.pdf", pdf.tobytes())}
    try:
        response = client.post(url + "/upload?background=true", files=files)
        assert response.status_code == 202
        assert started.wait(5)
        assert client.get(url).json()[0]["status"] == "processing"
        duplicate = client.post(url + "/upload?background=true", files=files)
        assert duplicate.json()["document_id"] == response.json()["document_id"]
        assert TestClient(app).get(url).json() == []
        invalid = {"file": ("broken.pdf", b"invalid")}
        assert client.post(url + "/upload?background=true", files=invalid).json()["status"] == "queued"
    finally:
        release.set()
    app.state.pdf_queue.worker.submit(lambda: None).result(timeout=30)
    assert {row["file_name"]: row["status"] for row in client.get(url).json()} == {
        "report.pdf": "ready", "broken.pdf": "failed",
    }


def test_shared_ocr_result_keeps_text_and_geometry():
    result = OCRPageResult("Doanh thu 500", [], 100, 200, "ocr", 98)
    page = select_page_text("", PipelineConfig(), lambda: result)
    assert page.ocr_status == "SUCCESS" and page.text == result.text
    assert page.image_width == 100 and page.geometry_source == "ocr"


def test_metadata_is_bound_to_pdf_bytes_not_upload_name(tmp_path, monkeypatch):
    paths = {"pdf_dir": tmp_path / "corpus", "metadata": tmp_path / "metadata.json"}
    paths["pdf_dir"].mkdir()
    source = paths["pdf_dir"] / "FPT.pdf"
    source.write_bytes(b"abc")
    write_json(paths["metadata"], [{"document_id": "FPT", "source_file": "FPT.pdf",
                                   "company": "FPT", "metadata_status": "VERIFIED"}])
    monkeypatch.setattr(chunking, "profile", lambda name: paths)
    copy = tmp_path / "renamed.pdf"
    copy.write_bytes(source.read_bytes())
    manifest = chunking._verified_manifest(copy, sha256(copy))
    assert json.loads(manifest.read_text(encoding="utf-8"))[0]["company"] == "FPT"
    other = tmp_path / "FPT.pdf"
    other.write_bytes(b"xyz")
    assert chunking._verified_manifest(other, sha256(other)) is None


def test_stale_turn_cannot_overwrite_or_recreate_a_session(tmp_path):
    repo = SQLiteRepository(tmp_path)
    assert repo.put("browser", "chat", {"revision": 0})
    assert repo.put("browser", "chat", {"revision": 1}, revision=0)
    assert not repo.put("browser", "chat", {"stale": True}, revision=0)
    assert SQLiteRepository(tmp_path).get("browser", "chat") == {"revision": 1}
    assert repo.delete("browser", "chat")
    assert not repo.put("browser", "chat", {"revision": 2}, revision=1)
    assert repo.get("browser", "chat") is None


def test_config_aliases(monkeypatch):
    for key in ("DEFAULT_PROVIDER", "CORS_ORIGINS", "OPENAI_BASE_URL"):
        monkeypatch.delenv(key, raising=False)
    monkeypatch.setenv("LLM_TYPE", "endpoint")
    monkeypatch.setenv("ENDPOINT_API_URL", "http://localhost:8001/v1/chat/completions")
    monkeypatch.setenv("BACKEND_CORS_ORIGINS", '["http://localhost:5173"]')
    config = Settings()
    assert config.default_provider == "openai"
    assert config.openai_base_url == "http://localhost:8001/v1"
    assert config.cors_origins == ["http://localhost:5173"]
