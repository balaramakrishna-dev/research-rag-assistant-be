"""Application settings, loaded from environment variables and ``.env``."""

from typing import Literal, Self

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    """Typed application settings.

    Each field is read from the environment variable of the same name
    (case-insensitive), then from ``.env``, then from its default.
    ``database_url`` has no default, so the app fails at startup without it.
    """

    database_url: str
    ollama_base_url: str = "http://localhost:11434"
    embedding_model: str = "nomic-embed-text"
    reranker_model: str = "cross-encoder/ms-marco-MiniLM-L-6-v2"
    llm_provider: Literal["ollama", "gemini"] = "ollama"
    llm_timeout_seconds: float = 120.0
    answer_hit_limit: int = Field(default=5, ge=1, le=20)
    answer_neighbors: int = Field(default=1, ge=0, le=5)
    llm_model: str = "mistral"
    query_rewrite_timeout_seconds: float = 60.0
    gemini_api_key: str | None = None
    gemini_model: str | None = None
    chunk_size: int = 800
    chunk_overlap: int = 200
    embedding_dimension: int = 768
    embedding_timeout_seconds: float = 120.0
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = "INFO"
    conversation_history_turns: int = Field(default=2, ge=0, le=10)
    max_upload_bytes: int = 20 * 1024 * 1024

    model_config = SettingsConfigDict(env_file=".env")

    @model_validator(mode="after")
    def _require_gemini_settings(self) -> Self:
        """Fail at startup, not on the first question, if Gemini is only half configured."""
        if self.llm_provider == "gemini" and not (self.gemini_api_key and self.gemini_model):
            raise ValueError("LLM_PROVIDER=gemini requires GEMINI_API_KEY and GEMINI_MODEL")
        return self

settings = Settings()
