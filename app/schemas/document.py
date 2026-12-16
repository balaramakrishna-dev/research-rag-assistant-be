"""API schemas for documents."""

from pydantic import BaseModel


class UploadAccepted(BaseModel):
    """Confirms that an upload was accepted and is being processed."""

    file_name: str
    status: str = "processing"
