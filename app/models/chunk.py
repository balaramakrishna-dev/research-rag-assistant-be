from dataclasses import dataclass

@dataclass(frozen=True, slots=True)
class NewChunk:
    chunk_index: int
    page_number: int
    content: str
    embedding: list[float]
    embedding_model: str

@dataclass(frozen=True, slots=True)
class ChunkHit:
    chunk_id: int
    document_id: int
    page_number: int
    content: str
    score: float

@dataclass(frozen=True, slots=True)
class SearchFilters:
    document_ids: tuple[int, ...] | None = None


@dataclass(frozen=True, slots=True)
class TextPiece:
    page_number: int
    section: str | None
    text: str


@dataclass(frozen=True, slots=True)
class NewChunk:
    chunk_index: int
    page_number: int
    content: str
    section: str | None
    embedding: list[float]
    embedding_model: str