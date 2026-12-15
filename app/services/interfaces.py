from typing import Protocol
from app.models.chunk import ChunkHit

class Embedder(Protocol):
    @property
    def dimension(self) -> int: ...

    def embed_query(self, text: str)  -> list[float]: ...

    def embed_document(self, texts: list[str]) -> list[list[float]]: ...


class Reranker(Protocol):
    def rerank(self, query: str, hits: list[ChunkHit], limit: int) -> list[ChunkHit]: ...


class TextSplitter(Protocol):
    def split_text(self, text: str) -> list[str]: ...