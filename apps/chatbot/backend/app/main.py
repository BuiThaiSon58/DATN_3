import json
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
import httpx
from starlette.concurrency import run_in_threadpool

from .chat_router import router as chat_router, sessions
from .config import get_settings
from .documents.router import router as documents_router
from .documents.jobs import PDFQueue
from .documents.storage import storage_root
from .repository import MongoRepository, SQLiteRepository
from .schemas import ProviderInfo

settings = get_settings()
frontend_dist = Path(__file__).resolve().parents[2] / "frontend" / "dist"


@asynccontextmanager
async def database(app: FastAPI):
    if settings.mongodb_uri:
        from pymongo import MongoClient

        client = await run_in_threadpool(MongoClient, settings.mongodb_uri, serverSelectionTimeoutMS=5000)
        with client:
            app.state.repository = await run_in_threadpool(MongoRepository, client[settings.mongodb_db_name])
            yield
    else:
        app.state.repository = SQLiteRepository(storage_root())
        yield


@asynccontextmanager
async def lifespan(app: FastAPI):
    async with database(app):
        queue = PDFQueue(storage_root(), app.state.repository)
        app.state.pdf_queue = queue
        try:
            yield
        finally:
            await run_in_threadpool(queue.worker.shutdown)


app = FastAPI(
    title="UI DATN Chat API",
    version="2.0.0",
    description="Hỏi đáp báo cáo tài chính với SG-STR, BM25 và đối chiếu kỳ của bằng chứng.",
    lifespan=lifespan,
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Content-Type"],
)
app.include_router(documents_router)
app.include_router(chat_router)
app.include_router(sessions)


@app.get("/api/health")
async def health() -> dict[str, str]:
    return {"status": "healthy", "default_provider": settings.default_provider,
            "database": "mongodb" if settings.mongodb_uri else "sqlite"}


@app.get("/api/providers", response_model=list[ProviderInfo])
async def providers() -> list[ProviderInfo]:
    ollama_available = False
    installed_models = set()
    try:
        async with httpx.AsyncClient(timeout=1.5) as client:
            response = await client.get(f"{settings.ollama_base_url}/api/tags")
            if response.is_success:
                installed_models = {
                    item.get("name") for item in response.json().get("models", []) if item.get("name")
                }
                ollama_available = settings.ollama_model in installed_models
    except (httpx.HTTPError, ValueError, AttributeError):
        pass

    return [
        ProviderInfo(id="ollama", name="Local llm (Ollama)", model=settings.ollama_model,
                     available=ollama_available, local=True, models=sorted(installed_models)),
        ProviderInfo(id="gemini", name="Gemini", model=settings.gemini_model, available=bool(settings.gemini_api_key)),
        ProviderInfo(id="openai", name="GPT", model=settings.openai_model, available=bool(settings.openai_api_key)),
        ProviderInfo(id="demo", name="Demo", model="demo", available=True, local=True),
    ]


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
