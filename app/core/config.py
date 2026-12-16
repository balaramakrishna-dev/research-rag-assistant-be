"""Application settings, loaded from environment variables and ``.env``."""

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
    llm_model: str = "mistral"
    query_rewrite_timeout_seconds: float = 60.0
    gemini_api_key: str | None = None
    chunk_size: int = 800
    chunk_overlap: int = 200
    embedding_dimension: int = 768
    max_upload_bytes: int = 20 * 1024 * 1024

    model_config = SettingsConfigDict(env_file=".env")

settings = Settings()
