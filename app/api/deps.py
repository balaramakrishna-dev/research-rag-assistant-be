"""Composition root: builds services and exposes them as FastAPI dependencies.

This is the only module that chooses concrete implementations. Other code depends
on the Protocols in ``app.services.interfaces``.
"""

import logging
from functools import lru_cache
from typing import Annotated

from fastapi import Depends
from langchain_text_splitters import RecursiveCharacterTextSplitter
from psycopg import Connection

from app.core.config import settings
from app.db.session import get_connection
from app.repositories import ChunkRepository, DocumentRepository
from app.services import (
    AnswerService,
    ChatLanguageModel,
    CrossEncoderReranker,
    Embedder,
    HybridSearchService,
    IngestionService,
    LanguageModel,
    OllamaEmbedder,
    OllamaQueryRewriter,
    QueryRewriter,
    Reranker,
    SectionSplitter,
    TextSplitter,
)
from app.services.loaders import DocxLoader, HtmlLoader, LoaderRegistry, PdfLoader, TextLoader

logger = logging.getLogger(__name__)


@lru_cache
def get_embedder() -> Embedder:
    """Return the shared embedding client."""
    logger.info("Creating embedder, model=%s", settings.embedding_model)
    return OllamaEmbedder(
        model=settings.embedding_model,
        base_url=settings.ollama_base_url,
        dimension=settings.embedding_dimension,
        timeout_seconds=settings.embedding_timeout_seconds,
    )

@lru_cache
def get_reranker() -> Reranker:
    """Return the shared reranker. The first call is slow because it loads the model."""
    logger.info("Creating reranker, model=%s", settings.reranker_model)
    return CrossEncoderReranker(model=settings.reranker_model)


@lru_cache
def get_query_rewriter() -> QueryRewriter:
    """Return the shared query rewriter."""
    logger.info("Creating query rewriter, model=%s", settings.llm_model)
    return OllamaQueryRewriter(
        model=settings.llm_model,
        base_url=settings.ollama_base_url,
        timeout_seconds=settings.query_rewrite_timeout_seconds,
    )


@lru_cache
def get_language_model() -> LanguageModel:
    """Return the shared language model for the configured provider.

    With Gemini, questions and document passages are sent to Google.
    """
    if settings.llm_provider == "gemini":
        from langchain_google_genai import ChatGoogleGenerativeAI

        logger.info("Creating language model, provider=gemini, model=%s", settings.gemini_model)
        return ChatLanguageModel(
            ChatGoogleGenerativeAI(
                model=settings.gemini_model,
                google_api_key=settings.gemini_api_key,
                timeout=settings.llm_timeout_seconds,
                max_retries=2,
            )
        )

    from langchain_ollama import ChatOllama

    logger.info("Creating language model, provider=ollama, model=%s", settings.llm_model)
    return ChatLanguageModel(
        ChatOllama(
            model=settings.llm_model,
            base_url=settings.ollama_base_url,
            temperature=0,
            num_ctx=8192,
            client_kwargs={"timeout": settings.llm_timeout_seconds},
        )
    )


@lru_cache
def get_text_splitter() -> TextSplitter:
    """Return the shared splitter, using the configured chunk size and overlap."""
    logger.debug("Creating text splitter, size=%d, overlap=%d", settings.chunk_size, settings.chunk_overlap)
    return RecursiveCharacterTextSplitter(
        chunk_size=settings.chunk_size,
        chunk_overlap=settings.chunk_overlap,
    )


@lru_cache
def get_loader_registry() -> LoaderRegistry:
    """Return the registry that maps each supported file extension to its loader."""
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
    """Build an ingestion service bound to the given connection.

    This is a plain function rather than a FastAPI dependency because background
    tasks and scripts also need it, outside any request.

    Args:
        conn: Open connection. The caller owns the transaction.
    """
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
QueryRewriterDep = Annotated[QueryRewriter, Depends(get_query_rewriter)]
LanguageModelDep = Annotated[LanguageModel, Depends(get_language_model)]


def get_chunk_repository(conn: ConnDep) -> ChunkRepository:
    """Return a chunk repository bound to the request's connection."""
    return ChunkRepository(conn)

ChunkRepoDep = Annotated[ChunkRepository, Depends(get_chunk_repository)]

def get_search_service(
    repo: ChunkRepoDep,
    embedder: EmbedderDep,
    reranker: RerankerDep,
    rewriter: QueryRewriterDep,
) -> HybridSearchService:
    """Return a hybrid search service for the current request."""
    return HybridSearchService(repo, embedder, reranker, rewriter)

SearchServiceDep = Annotated[HybridSearchService, Depends(get_search_service)]


def get_answer_service(search: SearchServiceDep, chunks: ChunkRepoDep, llm: LanguageModelDep) -> AnswerService:
    """Return an answer service for the current request."""
    return AnswerService(search, chunks, llm)

AnswerServiceDep = Annotated[AnswerService, Depends(get_answer_service)]

LoaderRegistryDep = Annotated[LoaderRegistry, Depends(get_loader_registry)]
