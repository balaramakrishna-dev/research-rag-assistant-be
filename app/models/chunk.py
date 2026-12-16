"""Domain models for document chunks and search."""

from dataclasses import dataclass

@dataclass(frozen=True, slots=True)
class ChunkHit:
    """A chunk returned by a search.

    ``score`` is only comparable within one result list. Its scale depends on the
    stage that set it: vector, BM25, rank fusion or reranker. ``section`` is None
    when the chunk comes before the document's first heading.
    """

    chunk_id: int
    document_id: int
    page_number: int
    section: str | None
    content: str
    score: float

@dataclass(frozen=True, slots=True)
class SearchResult:
    """Hits for a search, best first.

    ``rewritten_query`` is None when rewriting was off or gave no usable query.
    """

    hits: list[ChunkHit]
    rewritten_query: str | None = None

@dataclass(frozen=True, slots=True)
class SearchFilters:
    """Optional search restrictions. ``document_ids=None`` searches every document."""

    document_ids: tuple[int, ...] | None = None


@dataclass(frozen=True, slots=True)
class TextPiece:
    """A piece of split text, before it is embedded.

    ``section`` is the nearest heading above the text, or None before the first one.
    """

    page_number: int
    section: str | None
    text: str


@dataclass(frozen=True, slots=True)
class NewChunk:
    """An embedded chunk ready to be stored.

    ``chunk_index`` is the chunk's zero-based position within its document.
    """

    chunk_index: int
    page_number: int
    content: str
    section: str | None
    embedding: list[float]
    embedding_model: str
