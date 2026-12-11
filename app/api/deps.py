from functools import lru_cache
from typing import Annotated

from fastapi import Depends
from psycopg import Connection

from app.core.config import settings
from app.db.session import get_connection
from app.repositories.chunks import ChunkRepository
from app.services.embeddings import OllamaEmbedder
from app.services.interfaces import Embedder, Reranker
from app.services.search import HybridSearchService
from app.services.reranker import CrossEncoderReranker

@lru_cache
def get_embedder() -> Embedder:
    return OllamaEmbedder(
        model=settings.embedding_model,
        base_url=settings.ollama_base_url,
        dimension=settings.embedding_dimension,
    )

@lru_cache
def get_reranker() -> Reranker:
    return CrossEncoderReranker(model=settings.reranker_model)


ConnDep = Annotated[Connection, Depends(get_connection)]
EmbedderDep = Annotated[Embedder, Depends(get_embedder)]
RerankerDep = Annotated[Reranker, Depends(get_reranker)]


def get_chunk_repository(conn: ConnDep) -> ChunkRepository:
    return ChunkRepository(conn)

ChunkRepoDep = Annotated[ChunkRepository, Depends(get_chunk_repository)]

def get_search_service(repo: ChunkRepoDep, embedder: EmbedderDep, reranker: RerankerDep) -> HybridSearchService:
    return HybridSearchService(repo, embedder, reranker)

SearchServiceDep = Annotated[HybridSearchService, Depends(get_search_service)]