from functools import lru_cache
import json
from pathlib import Path
from typing import Literal

from dotenv import load_dotenv
from pydantic import AliasChoices, Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

# Shared OCR and storage helpers also read environment variables.
BACKEND_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BACKEND_DIR / ".env")


class Settings(BaseSettings):
    model_config = SettingsConfigDict(populate_by_name=True, frozen=True)
    default_provider: Literal["ollama", "gemini", "openai", "demo"] = Field(
        "ollama", validation_alias=AliasChoices("DEFAULT_PROVIDER", "LLM_TYPE")
    )
    llm_temperature: float = Field(0.7, ge=0, le=2)
    system_prompt: str = (
        "Bạn là trợ lý phân tích báo cáo tài chính. Trả lời bằng tiếng Việt tự nhiên, "
        "chuyên nghiệp và trung lập. Đi thẳng vào câu hỏi, dùng tiêu đề hoặc bảng khi chúng giúp người đọc. "
        "Viết quý III/2026 và 30/09/2026. Ghi rõ đơn vị và khi làm tròn. "
        "Phân biệt số công bố, phép tính đã xác minh và nhận định. Đặt trích dẫn ngay sau dữ kiện. "
        "Nêu phần đã xác minh, phần còn thiếu và giới hạn của kết luận. "
        "Giữ nguyên số, dấu, kỳ, phạm vi và nguồn đã được xác minh. Không tạo nguồn hoặc điền dữ liệu thiếu. "
        "Không suy ra tăng trưởng nếu thiếu kỳ so sánh, khả năng thanh toán nếu thiếu dữ liệu, "
        "hay dòng tiền thực tế từ lợi nhuận kế toán."
    )
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "gemma3:4b"
    ollama_qwen3_think: bool = False
    gemini_api_key: str = Field("", repr=False, validation_alias=AliasChoices("GEMINI_API_KEY", "GOOGLE_API_KEY"))
    gemini_model: str = "gemini-3.5-flash-lite"
    openai_base_url: str = Field("https://api.openai.com/v1",
                                 validation_alias=AliasChoices("OPENAI_BASE_URL", "ENDPOINT_API_URL"))
    openai_api_key: str = Field("", repr=False, validation_alias=AliasChoices("OPENAI_API_KEY", "ENDPOINT_API_KEY"))
    openai_model: str = Field("gpt-4.1-mini", validation_alias=AliasChoices("OPENAI_MODEL", "ENDPOINT_MODEL"))
    cors_origins_raw: str = Field(
        "http://localhost:5173,http://127.0.0.1:5173",
        validation_alias=AliasChoices("CORS_ORIGINS", "BACKEND_CORS_ORIGINS"),
    )
    mongodb_uri: str = Field("", repr=False)
    mongodb_db_name: str = "sgstr_chatbot"
    history_turns: int = Field(6, ge=0, le=49)

    @field_validator("default_provider", mode="before")
    @classmethod
    def provider_name(cls, value: str) -> str:
        name = value.strip().lower()
        return {"local": "ollama", "endpoint": "openai"}.get(name, name)

    @field_validator("ollama_base_url", "openai_base_url")
    @classmethod
    def normalize_url(cls, value: str) -> str:
        return value.strip().rstrip("/").removesuffix("/chat/completions")

    @field_validator("gemini_api_key", "openai_api_key")
    @classmethod
    def normalize_key(cls, value: str) -> str:
        return "" if value.strip() == "YOUR_API_KEY" else value.strip()

    @property
    def cors_origins(self) -> list[str]:
        raw = self.cors_origins_raw.strip()
        origins = json.loads(raw) if raw.startswith("[") else raw.split(",")
        return [origin.strip() for origin in origins if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
