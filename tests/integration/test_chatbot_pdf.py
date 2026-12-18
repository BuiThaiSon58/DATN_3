import json

import pymupdf
import pytest

pytest.importorskip("fastapi")
pytest.importorskip("dotenv")
pytest.importorskip("httpx")
pytest.importorskip("multipart")

from fastapi.testclient import TestClient

from apps.chatbot.backend.app.main import app


def test_upload_deduplicates_pdf_and_returns_page_citations(tmp_path, monkeypatch):
    monkeypatch.setenv("SGSTR_APP_STORAGE", str(tmp_path))
    with pymupdf.open() as document:
        page = document.new_page()
        page.insert_text((50, 100), "Cash equivalent balance was 500000 at the end of the financial year.")
        page.insert_text((50, 130), "Annual financial statements for shareholders and independent auditors.")
        pdf = document.tobytes()

    with TestClient(app) as client:
        uploaded = client.post("/api/documents/upload", files={"file": ("cash.pdf", pdf, "application/pdf")})
        assert uploaded.status_code == 201
        record = uploaded.json()
        assert record["status"] == "ready" and record["chunk_count"] > 0
        assert client.post("/api/documents/upload", files={"file": ("copy.pdf", pdf)}).json() == record
        response = client.post("/api/chat/stream", json={
            "provider": "demo", "document_ids": [record["document_id"]],
            "messages": [{"role": "user", "content": "cash equivalent balance"}],
        })
        events = [json.loads(line[6:]) for line in response.text.splitlines() if line.startswith("data: ")]
        assert any(event["type"] == "chunk" and "500000" in event["content"] for event in events)
        citation = next(event["items"][0] for event in events if event["type"] == "citations")
        assert citation["page"] == 1
        assert client.get(citation["url"].split("#", 1)[0]).content == pdf
        invalid = client.post("/api/documents/upload", files={"file": ("invalid.pdf", b"not a PDF")})
        assert invalid.status_code == 422
        assert len(list((tmp_path / "documents").iterdir())) == 1
