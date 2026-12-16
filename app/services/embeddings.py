"""Embedding client backed by Ollama."""

import logging
import time
from collections.abc import Callable

from langchain_ollama import OllamaEmbeddings

from app.core.exceptions import EmbeddingError

logger = logging.getLogger(__name__)

_BATCH_SIZE = 64


class OllamaEmbedder:
    """Creates embeddings with a local Ollama model.

    Adds the ``search_query:`` and ``search_document:`` prefixes that
    nomic-embed-text expects. Queries and documents must use the right one for
    their vectors to match well.
    """

    def __init__(self, model: str, base_url: str, dimension: int, timeout_seconds: float = 120.0) -> None:
        """Create the Ollama client.

        Args:
            model: Ollama embedding model name.
            base_url: URL of the Ollama server.
            dimension: Vector length the model must produce.
            timeout_seconds: How long to wait for each request.
        """
        self._client = OllamaEmbeddings(
            model=model,
            base_url=base_url,
            client_kwargs={"timeout": timeout_seconds},
        )
        self._dimension = dimension

    @property
    def dimension(self) -> int:
        """Length of the vectors this embedder produces."""
        return self._dimension

    def embed_query(self, text: str) -> list[float]:
        """Embed a search query.

        Raises:
            EmbeddingError: If Ollama fails or returns an unusable vector.
        """
        started = time.perf_counter()
        [vector] = self._embed(lambda: [self._client.embed_query(f"search_query: {text}")], expected=1)
        logger.debug("Embedded query in %.2fs", time.perf_counter() - started)
        return vector

    def embed_document(self, texts: list[str]) -> list[list[float]]:
        """Embed document texts, returning one vector per text in the same order.

        Texts are sent in batches, so the timeout does not limit document length.

        Raises:
            EmbeddingError: If Ollama fails or returns unusable vectors.
        """
        started = time.perf_counter()
        vectors: list[list[float]] = []
        for start in range(0, len(texts), _BATCH_SIZE):
            batch = [f"search_document: {text}" for text in texts[start : start + _BATCH_SIZE]]
            vectors += self._embed(lambda batch=batch: self._client.embed_documents(batch), expected=len(batch))
        logger.info("Embedded %d texts in %.1fs", len(texts), time.perf_counter() - started)
        return vectors

    def _embed(self, request: Callable[[], list[list[float]]], expected: int) -> list[list[float]]:
        """Run an embedding request and check the number and length of its vectors."""
        try:
            vectors = request()
        except Exception as exc:
            raise EmbeddingError(f"{type(exc).__name__}: {exc}") from exc
        if len(vectors) != expected:
            raise EmbeddingError(f"Expected {expected} vectors but received {len(vectors)}")
        if any(len(vector) != self._dimension for vector in vectors):
            raise EmbeddingError(f"Expected vectors of length {self._dimension}. Check EMBEDDING_MODEL")
        return vectors
