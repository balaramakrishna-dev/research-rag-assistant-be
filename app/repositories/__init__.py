"""Data access: every SQL query the application runs on its tables lives here."""

from app.repositories.chunks import ChunkRepository
from app.repositories.documents import DocumentRepository
from app.repositories.ingestion_jobs import IngestionJobRepository

__all__ = [
    "ChunkRepository",
    "DocumentRepository",
    "IngestionJobRepository",
]
