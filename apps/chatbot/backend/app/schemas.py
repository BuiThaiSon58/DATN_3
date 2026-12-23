from typing import Annotated, Literal

from pydantic import BaseModel, Field, StringConstraints, field_validator

Question = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=50_000)]
DocumentId = Annotated[str, Field(pattern=r"^doc_[a-f0-9]{64}$")]


class ChatMessage(BaseModel):
    role: Literal["user", "assistant", "system"]
    content: str = Field(min_length=1, max_length=50_000)


class RetrievalOptions(BaseModel):
    document_ids: list[DocumentId] = Field(default_factory=list, max_length=50)
    ranking: Literal["bm25", "hard", "soft"] | None = None
    sgstr: bool = True
    top_k: int | None = Field(default=None, ge=1, le=30)


class SearchRequest(RetrievalOptions):
    question: Question
    document_ids: list[DocumentId] = Field(min_length=1, max_length=50)


class GenerationOptions(RetrievalOptions):
    web_search: Literal["off", "auto", "on"] = "off"
    provider: Literal["ollama", "gemini", "openai", "demo"] | None = None
    model: str | None = Field(default=None, max_length=200)
    temperature: float | None = Field(default=None, ge=0, le=2)


class SessionMessage(GenerationOptions):
    request_id: str | None = Field(default=None, max_length=100, min_length=1)
    revision: int | None = Field(default=None, ge=0)
    message: Question


class ChatRequest(GenerationOptions):
    messages: list[ChatMessage] = Field(min_length=1, max_length=100)

    @field_validator("messages")
    @classmethod
    def require_last_user_message(cls, messages: list[ChatMessage]) -> list[ChatMessage]:
        if messages[-1].role != "user":
            raise ValueError("Tin nhắn cuối cùng phải có role là user")
        if not messages[-1].content.strip():
            raise ValueError("Câu hỏi không được để trống")
        return messages


class ProviderInfo(BaseModel):
    id: str
    name: str
    model: str
    available: bool
    local: bool = False
    models: list[str] = Field(default_factory=list)

