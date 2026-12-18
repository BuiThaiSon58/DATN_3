import json
import logging
from collections.abc import AsyncIterator
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from fastapi.staticfiles import StaticFiles
import httpx
from starlette.concurrency import run_in_threadpool

from .config import get_settings
from .documents.router import router as documents_router
from .documents.search import grounded_prompt, retrieve_evidence
from .documents.storage import storage_root
from .providers import ProviderError, stream_demo, stream_gemini, stream_ollama, stream_openai
from .schemas import ChatMessage, ChatRequest, ProviderInfo

logger = logging.getLogger(__name__)
settings = get_settings()
frontend_dist = Path(__file__).resolve().parents[2] / "frontend" / "dist"

app = FastAPI(
    title="UI DATN Chat API",
    version="1.0.0",
    description="Chatbot hỏi đáp PDF với bằng chứng từ SG-STR và BM25.",
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=False,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["Content-Type"],
)
app.include_router(documents_router)


def event(event_type: str, **payload: object) -> str:
    return f"data: {json.dumps({'type': event_type, **payload}, ensure_ascii=False)}\n\n"


@app.get("/api/health")
async def health() -> dict[str, str]:
    return {"status": "healthy", "default_provider": settings.default_provider}


@app.get("/api/providers", response_model=list[ProviderInfo])
async def providers() -> list[ProviderInfo]:
    ollama_available = False
    try:
        async with httpx.AsyncClient(timeout=1.5) as client:
            response = await client.get(f"{settings.ollama_base_url}/api/tags")
            if response.is_success:
                installed_models = {
                    item.get("name") for item in response.json().get("models", []) if item.get("name")
                }
                ollama_available = settings.ollama_model in installed_models
    except httpx.HTTPError:
        pass

    return [
        ProviderInfo(id="ollama", name="Local llm (Ollama)", model=settings.ollama_model, available=ollama_available, local=True),
        ProviderInfo(id="gemini", name="Gemini", model=settings.gemini_model, available=bool(settings.gemini_api_key)),
        ProviderInfo(id="openai", name="GPT", model=settings.openai_model, available=bool(settings.openai_api_key)),
        ProviderInfo(id="demo", name="Demo", model="demo", available=True, local=True),
    ]


@app.post("/api/chat/stream")
async def chat_stream(request: ChatRequest) -> StreamingResponse:
    async def generate() -> AsyncIterator[str]:
        provider = request.provider or settings.default_provider
        model_by_provider = {
            "ollama": settings.ollama_model,
            "gemini": settings.gemini_model,
            "openai": settings.openai_model,
            "demo": "demo",
        }
        model = request.model or model_by_provider[provider]
        messages = request.messages
        if provider in {"ollama", "openai"} and not any(item.role == "system" for item in messages):
            messages = [ChatMessage(role="system", content=settings.system_prompt), *messages]

        user_query = next((item.content for item in reversed(messages) if item.role == "user"), "")
        extracted_query = " ".join(user_query.split())
        history_count = sum(1 for item in messages if item.role in {"user", "assistant"}) - 1

        yield event(
            "trace",
            stage="extract_query",
            status="complete",
            title="Trích xuất query người dùng",
            detail=extracted_query[:1000],
            source="Tin nhắn người dùng hiện tại",
        )
        yield event("meta", provider=provider, model=model)
        yield event(
            "trace",
            stage="context",
            status="complete",
            title="Chuẩn bị ngữ cảnh hội thoại",
            detail=f"Đã đưa {max(history_count, 0)} tin nhắn trước đó vào ngữ cảnh của yêu cầu.",
            source="Lịch sử conversation hiện tại",
        )
        yield event(
            "trace",
            stage="reasoning_summary",
            status="running",
            title="Lập kế hoạch xử lý",
            detail="Xác định mục tiêu câu hỏi, đối chiếu ngữ cảnh hiện có và chuẩn bị câu trả lời trực tiếp.",
            source="Processing trace của backend",
        )
        try:
            if request.document_ids:
                try:
                    evidence = await run_in_threadpool(retrieve_evidence, storage_root(), request.document_ids, extracted_query)
                except FileNotFoundError:
                    yield event("error", message="Tài liệu đã chọn chưa có chỉ mục hoặc đã bị di chuyển. Hãy tải lại PDF.")
                    return
                yield event("trace", stage="retrieval", status="complete", title="Truy hồi bằng chứng PDF",
                            detail=f"Tìm được {len(evidence)} đoạn trong các tài liệu đã chọn.",
                            source="BM25 và xếp hạng theo provenance")
                yield event("citations", items=[{key: item[key] for key in (
                    "number", "document_id", "file_name", "page", "chunk_id", "url"
                )} for item in evidence])
                if not evidence or provider == "demo":
                    text = "\n\n".join(f"[{item['number']}] {item['excerpt']}" for item in evidence)
                    text = text or "Chưa tìm thấy bằng chứng phù hợp trong các PDF đã chọn."
                    yield event("chunk", content=text)
                    yield event("done", chunk_count=1, character_count=len(text))
                    return
                messages = [*messages[:-1], messages[-1].model_copy(update={
                    "content": grounded_prompt(user_query, evidence),
                })]

            if provider == "ollama":
                iterator = stream_ollama(settings, messages, model, request.temperature)
            elif provider == "gemini":
                iterator = stream_gemini(settings, messages, model, request.temperature)
            elif provider == "openai":
                iterator = stream_openai(settings, messages, model, request.temperature)
            else:
                iterator = stream_demo(messages)

            chunk_count = 0
            character_count = 0
            async for chunk in iterator:
                chunk_count += 1
                character_count += len(chunk)
                yield event("chunk", content=chunk)
            yield event(
                "trace",
                stage="finalize",
                status="complete",
                title="Hoàn thiện phản hồi",
                detail=f"Đã tổng hợp {chunk_count} phần dữ liệu thành câu trả lời cuối cùng.",
                source=f"{provider} · {model}",
            )
            yield event("done", chunk_count=chunk_count, character_count=character_count)
        except ProviderError as exc:
            yield event("error", message=str(exc))
        except Exception:
            logger.exception("Unexpected provider error")
            yield event("error", message="Có lỗi không mong muốn khi gọi mô hình AI.")

    return StreamingResponse(
        generate(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


if (frontend_dist / "index.html").is_file():
    frontend_policy = "; ".join(json.loads(
        (frontend_dist.parent / "content-security-policy.json").read_text(encoding="utf-8"),
    ))

    class FrontendFiles(StaticFiles):
        async def get_response(self, path, scope):
            response = await super().get_response(path, scope)
            response.headers["Content-Security-Policy"] = frontend_policy
            return response

    app.mount("/", FrontendFiles(directory=frontend_dist, html=True), name="frontend")
else:
    @app.get("/")
    async def root() -> dict[str, str]:
        return {"status": "ok", "service": "UI DATN Chat API", "docs": "/docs"}

