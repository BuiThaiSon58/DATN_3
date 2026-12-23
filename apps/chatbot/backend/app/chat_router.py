from collections.abc import AsyncIterator
from datetime import datetime, timezone
import json
import logging
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse
from starlette.concurrency import run_in_threadpool

from .chat_service import answer, trace
from . import dialogue, chat_service
from .config import get_settings
from .providers import ProviderError
from .repository import browser_id, repository, require_record
from .schemas import ChatMessage, ChatRequest, SearchRequest, SessionMessage
from .documents.search import search_documents
from .documents.storage import storage_root

router = APIRouter(tags=["Chat"])
sessions = APIRouter(prefix="/api/v1/chats", tags=["Conversations"])
logger = logging.getLogger(__name__)
DEFAULT_TITLE = "Cuộc trò chuyện mới"


def now() -> str:
    return datetime.now(timezone.utc).isoformat()


def summary(chat: dict) -> dict:
    return {key: chat[key] for key in ("id", "title", "created_at", "updated_at", "message_count", "revision")}


def save(store, owner: str, chat: dict) -> None:
    revision = chat["revision"]
    chat.update(updated_at=now(), revision=revision + 1, message_count=len(chat["messages"]))
    if not store.put(owner, chat["id"], chat, revision):
        raise HTTPException(409, "Hội thoại đã thay đổi. Hãy tải lại lịch sử.")


@router.post("/api/retrieval/search")
def search(request: SearchRequest) -> dict:
    try:
        return search_documents(storage_root(), request.question, request)
    except FileNotFoundError as exc:
        raise HTTPException(404, "Không tìm thấy chỉ mục của PDF đã chọn.") from exc
    except (ValueError, KeyError, OSError) as exc:
        logger.exception("Invalid PDF index")
        raise HTTPException(409, "Không thể xác minh dữ liệu truy hồi của PDF.") from exc


@sessions.post("/new", status_code=201)
def create_chat(owner: str = Depends(browser_id), store=Depends(repository)) -> dict:
    timestamp = now()
    chat = dict(id=uuid4().hex, title=DEFAULT_TITLE, created_at=timestamp, updated_at=timestamp,
                message_count=0, messages=[], revision=0)
    store.put(owner, chat["id"], chat)
    return summary(chat)


@sessions.get("")
def list_chats(owner: str = Depends(browser_id), store=Depends(repository)) -> list[dict]:
    chats = store.list(owner, include_messages=False)
    return sorted(map(summary, chats), key=lambda item: item["updated_at"], reverse=True)


@sessions.get("/{session_id}")
def history(session_id: str, owner: str = Depends(browser_id), store=Depends(repository)) -> dict:
    chat = require_record(store, owner, session_id)
    return dict(session_id=session_id, messages=chat["messages"], total=chat["message_count"], revision=chat["revision"])


@sessions.patch("/{session_id}/title")
def rename(session_id: str, new_title: str = Query(min_length=1, max_length=200, pattern=r"\S"),
           owner: str = Depends(browser_id), store=Depends(repository)) -> dict:
    chat = require_record(store, owner, session_id)
    chat["title"] = new_title.strip()
    save(store, owner, chat)
    return summary(chat)


@sessions.delete("/{session_id}", status_code=204)
def delete_chat(session_id: str, owner: str = Depends(browser_id), store=Depends(repository)) -> None:
    if not store.delete(owner, session_id):
        raise HTTPException(404, "Không tìm thấy hội thoại.")


async def stored_events(reply):
    yield dict(type="meta", provider=reply.get("provider", "demo"), model=reply.get("model", "demo"))
    if reply.get("retrieval"):
        yield dict(type="retrieval", **reply["retrieval"])
        yield trace("task", "Tiếp tục phân tích", reply["retrieval"].get("action", "Đọc lại lượt đã lưu"), "Hội thoại")
    if reply.get("web_sources"):
        yield dict(type="web_sources", items=reply["web_sources"], suggestions=reply.get("web_suggestions", ""))
    yield dict(type="citations", items=reply.get("sources", []))
    yield dict(type="chunk", content=reply["content"])


async def events(request: ChatRequest, *, chat=None, owner=None, store=None, request_id=None, replay=None) -> AsyncIterator[dict]:
    from time import perf_counter
    start, first_ms = perf_counter(), None
    chunks, sources, retrieval, model = [], [], None, {}
    started = now()
    try:
        user_id = uuid4().hex
        if replay:
            async for event in stored_events(replay):
                yield event
            yield dict(type="done", session_id=chat["id"], revision=chat["revision"], message_id=replay["id"],
                       character_count=len(replay["content"]), chunk_count=1)
            return
        reply = None
        if chat is not None:
            task = chat.get("tasks", {}).get(chat.get("active_task_id"))
            suggestion = None
            if task and dialogue.classify(request.messages[-1].content, task) == "NEW_QUERY":
                suggestion = await chat_service.suggest_followup(request)
            reply = await run_in_threadpool(dialogue.resume, chat, request, user_id, chat_service.storage_root(), suggestion)
            if reply:
                provider = request.provider or get_settings().default_provider
                reply.update(provider=provider, model=request.model or getattr(get_settings(), provider+"_model", provider))
        async for event in (stored_events(reply) if reply else answer(request)):
            if event["type"] == "chunk":
                if first_ms is None and event["content"].strip():
                    first_ms = round((perf_counter() - start) * 1000, 1)
                chunks.append(event["content"])
            elif event["type"] == "citations":
                sources = event["items"]
            elif event["type"] == "web_sources":
                model.update(web_sources=event["items"], web_suggestions=event["suggestions"])
            elif event["type"] == "retrieval":
                retrieval = {k: v for k, v in event.items() if k != "type"}
            elif event["type"] == "meta":
                model = {"provider": event["provider"], "model": event["model"]}
            yield event
        content = "".join(chunks)
        if not content.strip():
            raise ProviderError("Mô hình không trả về nội dung.")
        timing = dict(first_content_ms=first_ms, generation_ms=round((perf_counter() - start) * 1000, 1))
        done = dict(type="done", chunk_count=len(chunks), character_count=len(content), timing=timing)
        if chat is not None:
            question = request.messages[-1].content
            if not chat["messages"] and chat["title"] == DEFAULT_TITLE:
                chat["title"] = " ".join(question.split())[:80]
            user = dict(id=user_id, role="user", content=question, created_at=started, request_id=request_id,
                        session_id=chat["id"], document_ids=request.document_ids)
            assistant = dict(id=uuid4().hex, role="assistant", content=content, created_at=now(),
                             session_id=chat["id"], sources=sources, retrieval=retrieval, timing=timing, **model)
            assistant.update(sgstr=request.sgstr, web_search=request.web_search, document_ids=request.document_ids)
            if not reply:
                dialogue.begin(chat, request, user, assistant)
            else:
                assistant["task_action"] = (retrieval or {}).get("action", "CLARIFICATION")
                assistant["task_id"] = chat.get("active_task_id")
            chat["messages"].extend([user, assistant])
            await run_in_threadpool(save, store, owner, chat)
            done.update(session_id=chat["id"], message_id=assistant["id"], revision=chat["revision"])
        yield trace("finalize", "Hoàn thiện phản hồi", f"Đã nhận {len(content)} ký tự. "
                    f"Nội dung đầu tiên sau {first_ms} ms, hoàn tất sau {timing['generation_ms']} ms.", model["model"])
        yield done
    except HTTPException as exc:
        yield dict(type="error", message=exc.detail, status=exc.status_code)
    except ProviderError as exc:
        yield dict(type="error", message=str(exc), status=502)
    except Exception:
        logger.exception("Unable to complete chat")
        yield dict(type="error", message="Không thể hoàn tất lượt chat.", status=500)


def stream(items: AsyncIterator[dict]) -> StreamingResponse:
    async def generate():
        async for item in items:
            yield f"data: {json.dumps(item, ensure_ascii=False)}\n\n"

    return StreamingResponse(generate(), media_type="text/event-stream",
                             headers={"Cache-Control": "no-cache, no-transform", "X-Accel-Buffering": "no"})


@router.post("/api/chat/stream")
async def chat_stream(request: ChatRequest) -> StreamingResponse:
    return stream(events(request))


def prepare_turn(session_id: str, body: SessionMessage, owner: str = Depends(browser_id),
                 store=Depends(repository)):
    chat = require_record(store, owner, session_id)
    limit = get_settings().history_turns * 2
    history = chat["messages"][-limit:] if limit else []
    boundary = max((i for i, m in enumerate(history)
                    if m["role"] == "user" and set(m.get("document_ids", [])) != set(body.document_ids)),
                   default=-2)
    messages = []
    for i in range(boundary+2, len(history), 2):
        user, assistant = history[i:i+2]
        if assistant.get("task_action"):
            continue
        messages.extend(ChatMessage(role=m["role"], content=m["content"][:50_000]) for m in (user, assistant))
    messages.append(ChatMessage(role="user", content=body.message))
    request = ChatRequest(messages=messages, **body.model_dump(exclude={"message", "revision", "request_id"}))
    replay = None
    if body.request_id:
        for i, old in enumerate(chat["messages"]):
            if old.get("request_id") == body.request_id:
                replay = chat["messages"][i+1]
                if old["content"] != body.message or old["document_ids"] != body.document_ids or replay["sgstr"] != body.sgstr:
                    raise HTTPException(409, "Mã yêu cầu đã được sử dụng cho nội dung khác.")
                chat = {**chat, "messages": chat["messages"][:i+2]}
                break
    if replay is None and body.revision is not None and body.revision != chat["revision"]:
        raise HTTPException(409, "Hội thoại đã thay đổi. Hãy tải lại lịch sử.")
    return chat, events(request, chat=chat, owner=owner, store=store, request_id=body.request_id, replay=replay)


@sessions.post("/{session_id}/message/stream")
async def stream_message(turn=Depends(prepare_turn)) -> StreamingResponse:
    return stream(turn[1])


@sessions.post("/{session_id}/message")
async def send_message(turn=Depends(prepare_turn)) -> dict:
    chat, items = turn
    async for event in items:
        if event["type"] == "error":
            raise HTTPException(event["status"], event["message"])
    return dict(session_id=chat["id"], user_message=chat["messages"][-2], assistant_message=chat["messages"][-1])
