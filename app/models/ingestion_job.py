"""Domain model for background ingestion jobs."""

from dataclasses import dataclass
from datetime import datetime
from typing import Literal
from uuid import UUID

JobStatus = Literal["processing", "completed", "failed"]


@dataclass(frozen=True, slots=True)
class IngestionJob:
    """The progress and outcome of one upload.

    ``document_id`` becomes None again if the document is later deleted or replaced.
    ``error`` is safe to show to users and is set only when the job failed.
    """

    job_id: UUID
    file_name: str
    status: JobStatus
    document_id: int | None
    chunk_count: int | None
    skipped: bool
    error: str | None
    created_at: datetime
    finished_at: datetime | None
