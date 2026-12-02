#!/usr/bin/env python3
"""Small dependency-free Ollama client for the C2 benchmark runner."""

from __future__ import annotations

import json
import time
import urllib.error
import urllib.request
from typing import Any


class OllamaError(RuntimeError):
    """Raised when the local Ollama service cannot complete a request."""


def build_chat_request_body(
    *,
    model: str,
    prompt: str,
    response_schema: dict[str, Any],
    options: dict[str, Any],
    think: bool,
    keep_alive: str,
) -> dict[str, Any]:
    """Build the Ollama payload while keeping request- and option-level fields distinct."""
    return {
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "stream": False,
        "format": response_schema,
        "options": options,
        "think": think,
        "keep_alive": keep_alive,
    }


class OllamaClient:
    def __init__(
        self,
        base_url: str,
        timeout_seconds: int = 240,
        max_transport_retries: int = 1,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.timeout_seconds = timeout_seconds
        self.max_transport_retries = max_transport_retries

    def _request(self, method: str, endpoint: str, body: dict[str, Any] | None = None) -> dict[str, Any]:
        data = None if body is None else json.dumps(body).encode("utf-8")
        request = urllib.request.Request(
            f"{self.base_url}{endpoint}",
            data=data,
            method=method,
            headers={"Content-Type": "application/json"},
        )
        last_error: Exception | None = None
        for attempt in range(self.max_transport_retries + 1):
            try:
                with urllib.request.urlopen(request, timeout=self.timeout_seconds) as response:
                    payload = json.loads(response.read().decode("utf-8"))
                    if not isinstance(payload, dict):
                        raise OllamaError("Ollama returned a non-object JSON response")
                    return payload
            except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
                last_error = exc
                if attempt < self.max_transport_retries:
                    time.sleep(0.5 * (attempt + 1))
                    continue
                break
        raise OllamaError(f"Ollama request failed: {method} {endpoint}: {last_error}")

    def version(self) -> str:
        return str(self._request("GET", "/api/version").get("version", "UNKNOWN"))

    def models(self) -> list[dict[str, Any]]:
        response = self._request("GET", "/api/tags")
        models = response.get("models", [])
        if not isinstance(models, list):
            raise OllamaError("Ollama /api/tags response has no model list")
        return [model for model in models if isinstance(model, dict)]

    def require_model(self, model_tag: str) -> dict[str, Any]:
        for model in self.models():
            if model.get("name") == model_tag or model.get("model") == model_tag:
                return model
        raise OllamaError(f"Required local model is not installed: {model_tag}")

    def show_model(self, model_tag: str) -> dict[str, Any]:
        """Return model metadata used to verify runtime capabilities such as think=false."""
        return self._request("POST", "/api/show", {"model": model_tag})

    def running_models(self) -> list[dict[str, Any]]:
        """Return Ollama residency data; size_vram is recorded when the runtime exposes it."""
        response = self._request("GET", "/api/ps")
        models = response.get("models", [])
        if not isinstance(models, list):
            raise OllamaError("Ollama /api/ps response has no model list")
        return [model for model in models if isinstance(model, dict)]

    def chat_json(
        self,
        *,
        model: str,
        prompt: str,
        response_schema: dict[str, Any],
        options: dict[str, Any],
        think: bool,
        keep_alive: str,
    ) -> dict[str, Any]:
        request_body = build_chat_request_body(
            model=model,
            prompt=prompt,
            response_schema=response_schema,
            options=options,
            think=think,
            keep_alive=keep_alive,
        )
        started = time.perf_counter()
        response = self._request("POST", "/api/chat", request_body)
        elapsed = time.perf_counter() - started
        message = response.get("message")
        if not isinstance(message, dict) or not isinstance(message.get("content"), str):
            raise OllamaError("Ollama chat response has no message.content")
        return {
            "content": message["content"],
            "thinking": message.get("thinking"),
            "elapsed_seconds": elapsed,
            "request_parameters": {
                "model": model,
                "stream": False,
                "think": think,
                "keep_alive": keep_alive,
                "options": options,
            },
            "ollama_metrics": {
                key: response.get(key)
                for key in (
                    "done",
                    "done_reason",
                    "total_duration",
                    "load_duration",
                    "prompt_eval_count",
                    "prompt_eval_duration",
                    "eval_count",
                    "eval_duration",
                )
                if key in response
            },
        }
