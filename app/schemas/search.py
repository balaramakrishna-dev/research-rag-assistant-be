"""API schemas for search."""

from typing import Annotated

from pydantic import BaseModel, Field


class SearchRequest(BaseModel):
    """A search query with optional limit, document filter and rewriting."""

    query: str = Field(min_length=1, max_length=1000)
    limit: int = Field(default=5, ge=1, le=50)
    document_ids: list[Annotated[int, Field(ge=1)]] | None = Field(
        default=None,
        examples=[None],
        description="Optional. Omit, null or [] to search all documents.",
    )
    rewrite: bool = Field(
        default=False,
        description="Also search with an LLM-rewritten query. Slower, but can help with casual questions.",
    )


class SearchHit(BaseModel):
    """One matching chunk. A higher score means more relevant."""

    chunk_id: int
    document_id: int
    page_number: int
    section: str | None = Field(
        description="Heading the chunk appears under, or null if it comes before the first heading.",
    )
    content: str
    score: float


class SearchResponse(BaseModel):
    """The original query and its matching chunks, best first."""

    query: str
    rewritten_query: str | None = Field(
        default=None,
        description="The extra query that was searched, or null if none was used.",
    )
    hits: list[SearchHit]
