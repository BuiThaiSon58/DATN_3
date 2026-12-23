"""Offline acceptance checks. Use temporary storage and never send user data to providers."""
import json

import httpx
import pymupdf
import pytest
from fastapi.testclient import TestClient

from apps.chatbot.backend.app import chat_service, main
from apps.chatbot.backend.app.config import Settings
from apps.chatbot.backend.app.web_search import route


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("SGSTR_APP_STORAGE", str(tmp_path))
    cfg = Settings(mongodb_uri="", openai_api_key="qa-placeholder", gemini_api_key="qa-placeholder")
    monkeypatch.setattr(main, "settings", cfg)
    monkeypatch.setattr(chat_service, "get_settings", lambda: cfg)
    with TestClient(main.app) as http:
        yield http


def pdf_bytes(i):
    with pymupdf.open() as pdf:
        page = pdf.new_page()
        page.insert_text((50, 100), f"Annual report {i}. Cash equivalent balance was {500000+i} at year end.")
        page.insert_text((50, 130), "Financial statements for shareholders and independent auditors.")
        return pdf.tobytes()


def test_queue_ten_distinct_pdfs(client):
    ids = set()
    for i in range(10):
        response = client.post("/api/documents/upload?background=true",
                               files={"file": (f"report{i}.pdf", pdf_bytes(i))})
        assert response.status_code == 202
        ids.add(response.json()["document_id"])
    main.app.state.pdf_queue.worker.submit(lambda: None).result(timeout=60)
    records = client.get("/api/documents").json()
    assert len(ids) == len(records) == 10
    assert {r["document_id"] for r in records if r["status"] == "ready"} == ids


def test_exact_pdf_limit(client):
    import random
    limit = 50 * 1024**2
    with pymupdf.open(stream=pdf_bytes(10), filetype="pdf") as pdf:
        pdf.embfile_add("payload.bin", random.Random(1).randbytes(limit - 65536))
        raw = pdf.tobytes()
    split = raw.rindex(b"startxref")
    data = raw[:split] + b"%" + b"x" * (limit - len(raw) - 2) + b"\n" + raw[split:]
    assert len(data) == limit
    response = client.post("/api/documents/upload", files={"file": ("limit.pdf", data)})
    assert response.status_code == 201
    assert response.json()["status"] == "ready"


def test_padded_pdf_preserves_original(client):
    from apps.chatbot.backend.app.documents.chunking import _parser_bytes
    raw = pdf_bytes(11)
    split = raw.rindex(b"%%EOF")
    data = raw[:split] + b" " * (50 * 1024**2 - len(raw)) + raw[split:]
    assert _parser_bytes(data) == raw
    assert _parser_bytes(raw) is raw
    assert _parser_bytes(data + b"trailing data") == data + b"trailing data"
    response = client.post("/api/documents/upload", files={"file": ("padded.pdf", data)})
    assert response.status_code == 201
    assert client.get(f"/api/documents/{response.json()['document_id']}/pdf").content == data


def test_over_150_pages(client):
    with pymupdf.open() as doc:
        for i in range(151):
            page = doc.new_page()
            page.insert_text((50, 50), "Annual financial statements for shareholders and auditors.")
            page.insert_text((50, 800), "Repeated footer of the annual financial statements.")
            label = f"Division {chr(65 + i // 26)}{chr(65 + i % 26)}"
            page.insert_text((50, 360), f"{label} financial statements prepared for all shareholders.")
            page.insert_text((50, 390), f"{label} cash equivalent balance was {550000+i} at year end.")
        response = client.post("/api/documents/upload", files={"file": ("long.pdf", doc.tobytes())})
    assert response.status_code == 201
    assert response.json()["status"] == "ready"
    assert response.json()["chunk_count"] == 151
    pdf = client.get(f"/api/documents/{response.json()['document_id']}/pdf")
    with pymupdf.open(stream=pdf.content, filetype="pdf") as stored:
        assert len(stored) == 151


@pytest.mark.parametrize("name,size,status", [
    ("empty.pdf", 0, 400), ("other.csv", 12, 400),
    ("too-large.pdf", 50 * 1024**2 + 1, 413), ("large.txt", 10 * 1024**2 + 1, 413),
])
def test_upload_limits(client, name, size, status):
    response = client.post("/api/documents/upload", files={"file": (name, b"x" * size)})
    assert response.status_code == status
    assert client.get("/api/documents").json() == []


@pytest.mark.parametrize("question,mode,pdf,expected", [
    ("Các chỉ tiêu để nhận biết tình hình hoạt động kinh doanh của 1 công ty là gì?", "auto", True, (True, False)),
    ("Các chỉ tiêu để nhận biết tình hình hoạt động kinh doanh của 1 công ty là gì?", "off", True, (False, False)),
    ("Những chỉ tiêu nào phản ánh hoạt động của doanh nghiệp?", "auto", True, (True, False)),
    ("ROA là gì?", "auto", False, (True, False)),
    ("Doanh thu thuần FPT quý III năm 2026?", "auto", True, (False, True)),
    ("So sánh FPT với trung bình ngành", "auto", True, (True, True)),
    ("Tin tức mới nhất", "off", False, (False, False)),
    ("ROE là gì trong PDF đính kèm?", "auto", True, (False, True)),
    ("Tính ROE của FPT", "on", True, (True, True)),
])
def test_routing(question, mode, pdf, expected):
    assert route(question, mode, pdf) == expected


def events(client, mode, provider="openai", docs=None):
    response = client.post("/api/chat/stream", json={
        "provider": provider, "web_search": mode, "document_ids": docs or [],
        "messages": [{"role": "user", "content": "Cash balance so với trung bình ngành"}],
    })
    assert response.status_code == 200
    return [json.loads(line[6:]) for line in response.text.splitlines() if line.startswith("data: ")]


@pytest.mark.parametrize("status", [200, 401, 429, 503])
def test_hybrid_preserves_pdf(client, monkeypatch, status):
    doc = client.post("/api/documents/upload", files={"file": ("cash.pdf", pdf_bytes(0))}).json()
    calls = []

    async def stream(settings, messages, model, temperature):
        assert "500000" in messages[-1].content
        yield "500000 "
        yield "[1]"

    async def post(self, url, *, json, headers):
        calls.append(url)
        assert "500000" not in str(json)
        return httpx.Response(status, json={"output": [{"type": "message", "content": [{
            "type": "output_text", "text": "Sector benchmark – Trung bình ngành", "annotations": [{
                "type": "url_citation", "url": "https://example.org/industry", "title": "Industry"}]}]}]})

    monkeypatch.setattr(chat_service, "stream_openai", stream)
    monkeypatch.setattr(httpx.AsyncClient, "post", post)
    result = events(client, "auto", docs=[doc["document_id"]])
    assert len(calls) == 1 and result[-1]["type"] == "done"
    assert any(e["type"] == "citations" and e["items"][0]["page"] == 1 for e in result)
    answer = "".join(e["content"] for e in result if e["type"] == "chunk")
    assert "500000 [1]" in answer
    assert ("[W1]" in answer) == (status == 200)
    assert ("Sector benchmark" in answer) == (status == 200)
    assert "qa-placeholder" not in str(result)
    if status != 200:
        assert f"HTTP {status}" in answer


def test_off_skips_search(client, monkeypatch):
    async def stream(*args):
        yield "No web"

    async def forbidden(*args):
        pytest.fail("Web disabled")

    monkeypatch.setattr(chat_service, "stream_openai", stream)
    monkeypatch.setattr(chat_service, "lookup", forbidden)
    result = events(client, "off")
    assert result[-1]["type"] == "done"
    assert any(e.get("content") == "No web" for e in result)


@pytest.mark.parametrize("provider", ["demo", "ollama"])
def test_local_provider_does_not_call_cloud(client, provider):
    assert events(client, "on", provider)[-1]["type"] == "error"


def test_invalid_mode(client):
    assert client.post("/api/chat/stream", json={"web_search": "yes", "messages": [
        {"role": "user", "content": "Hello"}]}).status_code == 422


def test_web_wrong_year_does_not_support_industry_comparison(client, monkeypatch):
    async def stream(*args):
        yield "Cash equivalent 500001 [1]"

    monkeypatch.setattr(chat_service, "stream_openai", stream)
    async def post(*args, **kwargs):
        return httpx.Response(200, json={"output": [{"type": "message", "content": [{
            "type": "output_text", "text": "Trung bình ngành năm 2022 là 5%",
            "annotations": [{"type": "url_citation", "url": "https://example.org/old"}]}]}]})

    monkeypatch.setattr(httpx.AsyncClient, "post", post)
    doc = client.post("/api/documents/upload", files={"file": ("cash.pdf", pdf_bytes(1))}).json()
    response = client.post("/api/chat/stream", json={
        "provider": "openai", "web_search": "on", "document_ids": [doc["document_id"]],
        "messages": [{"role": "user", "content": "So với trung bình ngành 2026"}],
    })
    assert "2022" not in response.text and "Chưa xác nhận được dữ liệu" in response.text
