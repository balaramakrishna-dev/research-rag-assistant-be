"""Request and response schemas for the HTTP API."""

from app.schemas.document import UploadAccepted
from app.schemas.search import SearchHit, SearchRequest, SearchResponse

__all__ = [
    "SearchHit",
    "SearchRequest",
    "SearchResponse",
    "UploadAccepted",
]
