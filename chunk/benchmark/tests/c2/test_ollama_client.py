from __future__ import annotations

from ollama_client import build_chat_request_body


def test_chat_request_places_runtime_fields_at_correct_levels() -> None:
    options = {
        "temperature": 0.7,
        "top_p": 0.9,
        "top_k": 20,
        "repeat_penalty": 1.0,
        "num_predict": 1024,
        "num_ctx": 32768,
        "seed": 20261104,
    }
    body = build_chat_request_body(
        model="qwen3:4b-q4_K_M",
        prompt="test",
        response_schema={"type": "object"},
        options=options,
        think=False,
        keep_alive="5m",
    )

    assert body["think"] is False
    assert body["keep_alive"] == "5m"
    assert body["stream"] is False
    assert body["options"] == options
    assert "think" not in body["options"]
    assert "keep_alive" not in body["options"]

