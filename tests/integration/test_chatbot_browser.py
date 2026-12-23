"""Run after building the frontend. Uses installed Chrome and an isolated HTTP server."""
import socket
import threading
import time

import pytest
import uvicorn

pw = pytest.importorskip("playwright.sync_api")
from apps.chatbot.backend.app import main, chat_service
from apps.chatbot.backend.app.config import Settings


@pytest.fixture(scope="module")
def browser():
    with pw.sync_playwright() as driver:
        chrome = driver.chromium.launch(channel="chrome", headless=True)
        yield chrome
        chrome.close()


@pytest.fixture
def url(tmp_path, monkeypatch):
    assert (main.frontend_dist / "index.html").exists(), "Build frontend before running browser checks"
    monkeypatch.setenv("SGSTR_APP_STORAGE", str(tmp_path))
    settings = Settings(mongodb_uri="", default_provider="demo", openai_api_key="qa-placeholder",
                        ollama_base_url="http://127.0.0.1:1")
    monkeypatch.setattr(main, "settings", settings)
    monkeypatch.setattr(chat_service, "get_settings", lambda: settings)

    async def lookup(*args):
        return "Financial ratios [W1]", [{"title": "QA source", "url": "https://example.org/qa"}], ""

    monkeypatch.setattr(chat_service, "lookup", lookup)
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        addr = f"http://127.0.0.1:{sock.getsockname()[1]}"
        server = uvicorn.Server(uvicorn.Config(main.app, log_level="error"))
        thread = threading.Thread(target=server.run, kwargs={"sockets": [sock]}, daemon=True)
        thread.start()
        try:
            for _ in range(100):
                if server.started:
                    break
                time.sleep(.05)
            assert server.started
            yield addr
        finally:
            server.should_exit = True
            thread.join(timeout=5)


@pytest.mark.parametrize("width", [390, 1366])
def test_chat_web_controls_and_reload(browser, url, width):
    page = browser.new_page(viewport={"width": width, "height": 850})
    page.set_default_timeout(8000)
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    try:
        page.goto(url)
        model = page.get_by_label("Chọn mô hình AI")
        model.locator('option[value=openai]').wait_for(state="attached")
        model.select_option("demo")
        page.locator("textarea").fill("QA demo")
        page.locator("textarea").press("Enter")
        page.get_by_text("Chế độ demo đang hoạt động.", exact=True).wait_for()
        model.select_option("openai")
        assert page.get_by_label("Tra cứu web").count() == 0
        page.locator("textarea").fill("ROA là gì?")
        with page.expect_request("**/api/v1/chats/*/message/stream") as req:
            page.locator("textarea").press("Enter")
        assert req.value.post_data_json["web_search"] == "auto"
        source = page.locator(".web-sources a")
        source.wait_for()
        assert source.get_attribute("href") == "https://example.org/qa"
        assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
        page.locator(".send-button.stop").wait_for(state="hidden")
        page.reload()
        source.wait_for()
        assert not errors
    finally:
        page.close()


def test_fpt_continuation_after_reload(browser, url, monkeypatch):
    """Use the local index and a fresh browser cookie, with no production session writes."""
    import json
    from pathlib import Path

    root = Path(__file__).resolve().parents[2] / "storage/chatbot"
    record = next((root / "documents").glob("doc_e32a*/document.json"), None)
    if not record:
        pytest.skip("Local FPT Q3 index is unavailable")
    doc = json.loads(record.read_text("utf8"))
    monkeypatch.setattr(chat_service, "storage_root", lambda: root)
    page = browser.new_page(viewport={"width": 390, "height": 850})
    page.set_default_timeout(12000)
    try:
        page.route("**/api/documents", lambda route: route.fulfill(json=[doc]))
        page.goto(url)
        page.locator('textarea[placeholder*="báo cáo"]').wait_for()
        page.get_by_label("Chọn mô hình AI").select_option("demo")
        def send(question, expect):
            page.locator("textarea").fill(question)
            page.locator("textarea").press("Enter")
            try:
                page.locator(".assistant-message").last.get_by_text(expect, exact=False).first.wait_for()
            except pw.TimeoutError:
                pytest.fail(page.locator("body").inner_text()[-700:])
            page.locator(".send-button.stop").wait_for(state="hidden")
        send("Đánh giá tình hình tài chính hợp nhất FPT quý III/2026", "19,84%")
        send("Tổng tài sản 75.329.492.718.303 VND\nNợ phải trả 31.290.111.378.462 VND", "41,54%")
        page.evaluate("localStorage.removeItem('ui-datn-chats-v1')")
        page.reload()
        page.get_by_label("Mở thanh bên").click()
        page.get_by_text("Đánh giá tình hình tài chính hợp nhất FPT quý III/2026", exact=True).first.wait_for()
        page.get_by_text("Đánh giá tình hình tài chính hợp nhất FPT quý III/2026", exact=True).first.click()
        page.get_by_text("41,54%", exact=False).first.wait_for()
        send("Sửa nợ phải trả thành 30.000.000.000.000 VND", "39,83%")
        assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
    finally:
        page.close()
