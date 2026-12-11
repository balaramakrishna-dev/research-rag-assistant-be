from pydantic import BaseModel, Field

class SearchRequest(BaseModel):
    query: str = Field(min_length=1, max_length=1000)
    limit: int = Field(default=5, ge=1, le=50)

class SearchHit(BaseModel):
    chunk_id: int
    document_id: int
    page_number: int
    content: str
    score: float

class SearchRequest(BaseModel):
    query: str = Field(min_length=1, max_length=1000)
    limit: int = Field(default=5, ge=1, le=50)
    document_ids: list[int] | None = Field(default=None, min_length=1)
