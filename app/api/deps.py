from functools import lru_cache

from app.core.config import settings
from app.services.embeddings import OllamaEmbedder
from app.services.interfaces import Embedder

@lru_cache
def get_embedder() -> Embedder:
    return OllamaEmbedder(
        model=settings.embedding_model,
        base_url=settings.ollama_base_url,
        dimension=settings.embedding_dimension,
    )