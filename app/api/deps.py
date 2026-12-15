from functools import lru_cache
from typing import Annotated

from fastapi import Depends
from psycopg import Connection
from langchain_text_splitters import RecursiveCharacterTextSplitter

from app.core.config import settings
from app.db.session import get_connection
from app.repositories.chunks import ChunkRepository
from app.services.chunking import SectionSplitter
from app.services.embeddings import OllamaEmbedder
from app.services.interfaces import Embedder, Reranker, TextSplitter
from app.services.search import HybridSearchService
from app.services.reranker import CrossEncoderReranker
from app.repositories.documents import DocumentRepository
from app.services.ingestion import IngestionService
from app.services.loaders.pdf import PdfLoader
from app.services.loaders.registry import LoaderRegistry
from app.services.loaders.text import TextLoader
from app.services.loaders.docx import DocxLoader
from app.services.loaders.html import HtmlLoader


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


@lru_cache
def get_text_splitter() -> TextSplitter:
    return RecursiveCharacterTextSplitter(
        chunk_size=settings.chunk_size,
        chunk_overlap=settings.chunk_overlap,
    )


@lru_cache
def get_loader_registry() -> LoaderRegistry:
    text_loader = TextLoader()
    html_loader = HtmlLoader()
    return LoaderRegistry({
        ".pdf": PdfLoader(),
        ".txt": text_loader,
        ".md": text_loader,
        ".docx": DocxLoader(),
        ".html": html_loader,
        ".htm": html_loader,
    })


def build_ingestion_service(conn: Connection) -> IngestionService:
    """Composition root for ingestion; used outside request scope too."""
    return IngestionService(
        DocumentRepository(conn),
        ChunkRepository(conn),
        get_loader_registry(),
        get_embedder(),
        SectionSplitter(get_text_splitter()),
        settings.embedding_model,
    )

ConnDep = Annotated[Connection, Depends(get_connection)]
EmbedderDep = Annotated[Embedder, Depends(get_embedder)]
RerankerDep = Annotated[Reranker, Depends(get_reranker)]


def get_chunk_repository(conn: ConnDep) -> ChunkRepository:
    return ChunkRepository(conn)

ChunkRepoDep = Annotated[ChunkRepository, Depends(get_chunk_repository)]

def get_search_service(repo: ChunkRepoDep, embedder: EmbedderDep, reranker: RerankerDep) -> HybridSearchService:
    return HybridSearchService(repo, embedder, reranker)

SearchServiceDep = Annotated[HybridSearchService, Depends(get_search_service)]

LoaderRegistryDep = Annotated[LoaderRegistry, Depends(get_loader_registry)]