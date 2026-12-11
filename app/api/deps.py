from functools import lru_cache
from typing import Annotated

from fastapi import Depends
from psycopg import Connection

from app.core.config import settings
from app.db.session import get_connection
from app.repositories.chunks import ChunkRepository
from app.services.embeddings import OllamaEmbedder
from app.services.interfaces import Embedder
from app.services.search import HybridSearchService

@lru_cache
def get_embedder() -> Embedder:
    return OllamaEmbedder(
        model=settings.embedding_model,
        base_url=settings.ollama_base_url,
        dimension=settings.embedding_dimension,
    )

ConnDep = Annotated[Connection, Depends(get_connection)]
EmbedderDep = Annotated[Embedder, Depends(get_embedder)]

def get_chunk_repository(conn: ConnDep) -> ChunkRepository:
    return ChunkRepository(conn)

ChunkRepoDep = Annotated[ChunkRepository, Depends(get_chunk_repository)]

def get_search_service(repo: ChunkRepoDep, embedder: EmbedderDep) -> HybridSearchService:
    return HybridSearchService(repo, embedder)

SearchServiceDep = Annotated[HybridSearchService, Depends(get_search_service)]