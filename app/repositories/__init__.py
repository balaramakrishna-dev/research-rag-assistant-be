"""Data access: every SQL query the application runs on its tables lives here."""

from app.repositories.chunks import ChunkRepository
from app.repositories.documents import DocumentRepository

__all__ = [
    "ChunkRepository",
    "DocumentRepository",
]
