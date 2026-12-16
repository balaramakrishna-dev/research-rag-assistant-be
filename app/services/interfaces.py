"""Protocols that services depend on.

Any class with matching methods satisfies a Protocol without inheriting from it,
so implementations can be swapped in ``app.api.deps`` or faked in tests.
"""

from collections.abc import AsyncIterator
from typing import Protocol

from app.models import ChunkHit, LoadedDocument


class Embedder(Protocol):
    """Converts text into embedding vectors."""

    @property
    def dimension(self) -> int:
        """Length of the vectors this embedder produces."""

    def embed_query(self, text: str)  -> list[float]:
        """Embed a search query."""

    def embed_document(self, texts: list[str]) -> list[list[float]]:
        """Embed document texts, returning one vector per text in the same order."""


class Reranker(Protocol):
    """Reorders search hits by relevance to the query."""

    def rerank(self, query: str, hits: list[ChunkHit], limit: int) -> list[ChunkHit]:
        """Return the ``limit`` most relevant hits, best first, with updated scores."""


class QueryRewriter(Protocol):
    """Rewrites user questions into better search queries."""

    def rewrite(self, query: str) -> str | None:
        """Return a rewritten query, or None if no usable rewrite is available."""


class LanguageModel(Protocol):
    """Generates text from instructions and a prompt."""

    async def generate(self, instructions: str, prompt: str) -> str:
        """Return the model's reply, or raise LanguageModelError if it fails."""

    def stream(self, instructions: str, prompt: str) -> AsyncIterator[str]:
        """Yield the reply piece by piece, or raise LanguageModelError if it fails."""


class TextSplitter(Protocol):
    """Splits text into smaller chunks."""

    def split_text(self, text: str) -> list[str]:
        """Split text into chunks, in reading order."""


class DocumentLoader(Protocol):
    """Extracts text from one kind of file."""

    def accepts(self, data: bytes) -> bool:
        """Return whether the content is really this kind of file. Must be quick."""

    def load(self, data: bytes) -> LoadedDocument:
        """Extract the title and page text from raw file content."""
