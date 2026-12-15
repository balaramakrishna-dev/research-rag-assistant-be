from typing import Annotated

from pydantic import BaseModel, Field


class SearchRequest(BaseModel):
    query: str = Field(min_length=1, max_length=1000)
    limit: int = Field(default=5, ge=1, le=50)
    document_ids: list[Annotated[int, Field(ge=1)]] | None = Field(
        default=None,
        examples=[None],
        description="Optional. Omit, null or [] to search all documents.",
    )


class SearchHit(BaseModel):
    chunk_id: int
    document_id: int
    page_number: int
    content: str
    score: float


class SearchResponse(BaseModel):
    query: str
    hits: list[SearchHit]