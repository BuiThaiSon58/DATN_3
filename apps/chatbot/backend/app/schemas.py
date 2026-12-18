from typing import Literal

from pydantic import BaseModel, Field, field_validator


class ChatMessage(BaseModel):
    role: Literal["user", "assistant", "system"]
    content: str = Field(min_length=1, max_length=50_000)


class ChatRequest(BaseModel):
    messages: list[ChatMessage] = Field(min_length=1, max_length=100)
    document_ids: list[str] = Field(default_factory=list)
    provider: Literal["ollama", "gemini", "openai", "demo"] | None = None
    model: str | None = Field(default=None, max_length=200)
    temperature: float = Field(default=0.7, ge=0, le=2)

    @field_validator("messages")
    @classmethod
    def require_last_user_message(cls, messages: list[ChatMessage]) -> list[ChatMessage]:
        if messages[-1].role != "user":
            raise ValueError("Tin nhắn cuối cùng phải có role là user")
        return messages


class ProviderInfo(BaseModel):
    id: str
    name: str
    model: str
    available: bool
    local: bool = False

