"""Document upload endpoint."""

import logging
from pathlib import Path

from fastapi import APIRouter, BackgroundTasks, HTTPException, UploadFile, status

from app.api.deps import LoaderRegistryDep, build_ingestion_service
from app.core.config import settings
from app.db.session import pool
from app.schemas import UploadAccepted

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/documents", tags=["documents"])


def _ingest_in_background(file_name: str, data: bytes) -> None:
    """Ingest an uploaded file after the response has been sent.

    Uses its own pooled connection because the request has already finished.
    Failures are logged, not raised, since there is no client left to notify.

    Args:
        file_name: Original name of the uploaded file.
        data: Raw file content.
    """
    try:
        with pool.connection() as conn:
            result = build_ingestion_service(conn).ingest(file_name, data)
        logger.info("Ingested %s: %s", file_name, result)
    except Exception:
        logger.exception("Ingestion failed for %s", file_name)


@router.post("/upload", status_code=status.HTTP_202_ACCEPTED, response_model=UploadAccepted)
def upload_document(file: UploadFile, background_tasks: BackgroundTasks, loaders: LoaderRegistryDep) -> UploadAccepted:
    """Accept a PDF and ingest it in the background.

    Returns 202 before ingestion finishes, so a later failure appears only in the
    server logs. Uploading new content under an existing file name replaces that
    document.

    Returns 415 for unsupported file types and 413 for files over the size limit.
    """
    if file.content_type != "application/pdf" or not file.filename:
        raise HTTPException(status.HTTP_415_UNSUPPORTED_MEDIA_TYPE, "Only PDF files are supported")
    
    if not file.filename or Path(file.filename).suffix.lower() not in loaders.supported_extensions:
        raise HTTPException(
            status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            f"Supported types: {', '.join(sorted(loaders.supported_extensions))}",
        )

    data = file.file.read(settings.max_upload_bytes + 1)
    if len(data) > settings.max_upload_bytes:
        raise HTTPException(status.HTTP_413_CONTENT_TOO_LARGE, "File too large")

    background_tasks.add_task(_ingest_in_background, file.filename, data)
    return UploadAccepted(file_name=file.filename)
