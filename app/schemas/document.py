"""API schemas for documents."""

from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class UploadAccepted(BaseModel):
    """Confirms that an upload was accepted and is being processed."""

    job_id: UUID = Field(description="Use it with GET /documents/uploads/{job_id} to follow the upload.")
    file_name: str
    status: Literal["processing"] = "processing"


class UploadStatus(BaseModel):
    """The progress or outcome of an upload."""

    model_config = ConfigDict(from_attributes=True)

    job_id: UUID
    file_name: str
    status: Literal["processing", "completed", "failed"]
    document_id: int | None = Field(
        description="The stored document. Null until completed, or if it was later deleted or replaced.",
    )
    chunk_count: int | None = Field(description="Chunks stored by this upload. 0 if it was skipped.")
    skipped: bool = Field(description="True if identical content was already stored.")
    error: str | None = Field(description="Why the upload failed, or null.")
    created_at: datetime
    finished_at: datetime | None
