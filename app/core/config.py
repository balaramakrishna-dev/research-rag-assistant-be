from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    database_url: str
    ollama_base_url: str = "http://localhost:11434"
    embedding_model: str = "nomic-embed-text"
    reranker_model: str = "cross-encoder/ms-marco-MiniLM-L-6-v2"
    llm_model: str = "mistral"
    gemini_api_key: str | None = None
    chunk_size: int = 800
    chunk_overlap: int = 200
    embedding_dimension: int = 768
    max_upload_bytes: int = 20 * 1024 * 1024

    model_config = SettingsConfigDict(env_file=".env")

settings = Settings()