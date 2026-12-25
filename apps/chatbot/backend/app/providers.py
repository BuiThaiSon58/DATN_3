import asyncio
import json
from collections.abc import AsyncIterator

import httpx

from .config import Settings
from .schemas import ChatMessage


class ProviderError(RuntimeError):
    pass


def _detail(response: httpx.Response) -> str:
    try:
        body = response.json()
        return str(body.get("error", {}).get("message") or body.get("detail") or body)
    except Exception:
        return response.text[:500] or f"HTTP {response.status_code}"


async def stream_ollama(
    settings: Settings, messages: list[ChatMessage], model: str, temperature: float
) -> AsyncIterator[str]:
    payload = {
        "model": model,
        "messages": [message.model_dump() for message in messages],
        "stream": True,
        "options": {"temperature": temperature},
    }
    if messages and "Bằng chứng PDF:" in messages[-1].content:
        payload.update(keep_alive="15m")
        payload["options"].update(num_predict=220, num_ctx=4096)
    timeout = httpx.Timeout(120.0, connect=10.0)
    try:
        async with httpx.AsyncClient(timeout=timeout) as client:
            # A thinking-only model may emit its entire reasoning as content if
            # think=False is forced. Only opt out on switchable Qwen3 templates.
            if model.rsplit("/", 1)[-1].split(":", 1)[0].lower() == "qwen3" and not settings.ollama_qwen3_think:
                try:
                    info = await client.post(f"{settings.ollama_base_url}/api/show", json={"model": model}, timeout=3)
                    details = info.json() if info.is_success else {}
                    if "/no_think" in details.get("template", ""):
                        payload["think"] = False
                except (httpx.HTTPError, ValueError):
                    pass
            async with client.stream("POST", f"{settings.ollama_base_url}/api/chat", json=payload) as response:
                if response.status_code >= 400:
                    await response.aread()
                    raise ProviderError(f"Ollama: {_detail(response)}")
                async for line in response.aiter_lines():
                    if not line:
                        continue
                    data = json.loads(line)
                    if data.get("error"):
                        raise ProviderError(str(data["error"]))
                    content = data.get("message", {}).get("content", "")
                    if content:
                        yield content
    except httpx.ConnectError as exc:
        raise ProviderError(
            "Không kết nối được Ollama. Hãy chạy Ollama và tải model được cấu hình."
        ) from exc
    except httpx.TimeoutException as exc:
        raise ProviderError("Ollama phản hồi quá thời gian cho phép.") from exc


async def stream_gemini(
    settings: Settings, messages: list[ChatMessage], model: str, temperature: float
) -> AsyncIterator[str]:
    if not settings.gemini_api_key:
        raise ProviderError("Chưa cấu hình GEMINI_API_KEY trong backend/.env")

    contents = []
    for message in messages:
        if message.role == "system":
            continue
        contents.append(
            {
                "role": "model" if message.role == "assistant" else "user",
                "parts": [{"text": message.content}],
            }
        )
    payload = {
        "contents": contents,
        "systemInstruction": {"parts": [{"text": settings.system_prompt}]},
        "generationConfig": {"temperature": temperature},
    }
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:streamGenerateContent"
    params = {"alt": "sse"}
    headers = {"x-goog-api-key": settings.gemini_api_key}
    timeout = httpx.Timeout(120.0, connect=10.0)
    async with httpx.AsyncClient(timeout=timeout) as client:
        async with client.stream("POST", url, params=params, headers=headers, json=payload) as response:
            if response.status_code >= 400:
                await response.aread()
                raise ProviderError(f"Gemini: {_detail(response)}")
            async for line in response.aiter_lines():
                if not line.startswith("data: "):
                    continue
                data = json.loads(line[6:])
                parts = data.get("candidates", [{}])[0].get("content", {}).get("parts", [])
                text = "".join(part.get("text", "") for part in parts if not part.get("thought"))
                if text:
                    yield text


async def stream_openai(
    settings: Settings, messages: list[ChatMessage], model: str, temperature: float
) -> AsyncIterator[str]:
    if not settings.openai_api_key:
        raise ProviderError("Chưa cấu hình OPENAI_API_KEY trong backend/.env")

    payload = {
        "model": model,
        "messages": [message.model_dump() for message in messages],
        "temperature": temperature,
        "stream": True,
    }
    headers = {"Authorization": f"Bearer {settings.openai_api_key}"}
    timeout = httpx.Timeout(120.0, connect=10.0)
    async with httpx.AsyncClient(timeout=timeout) as client:
        async with client.stream(
            "POST", f"{settings.openai_base_url}/chat/completions", json=payload, headers=headers
        ) as response:
            if response.status_code >= 400:
                await response.aread()
                raise ProviderError(f"OpenAI-compatible API: {_detail(response)}")
            async for line in response.aiter_lines():
                if not line.startswith("data: ") or line == "data: [DONE]":
                    continue
                data = json.loads(line[6:])
                choices = data.get("choices")
                if not choices:
                    continue
                content = choices[0].get("delta", {}).get("content")
                if content:
                    yield content


async def stream_demo(messages: list[ChatMessage]) -> AsyncIterator[str]:
    question = messages[-1].content
    answer = (
        "**Chế độ demo đang hoạt động.**\n\n"
        f"Mình đã nhận được câu hỏi: “{question}”\n\n"
        "Để nhận câu trả lời từ AI thật, hãy chọn **Ollama**, **Gemini** hoặc "
        "**OpenAI-compatible** và cấu hình biến môi trường tương ứng trong `backend/.env`."
    )
    for word in answer.split(" "):
        yield word + " "
        await asyncio.sleep(0.025)

