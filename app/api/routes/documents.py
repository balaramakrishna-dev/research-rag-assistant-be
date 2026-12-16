"""Document upload and upload status endpoints."""

import logging
from pathlib import PurePath
from uuid import UUID

from fastapi import APIRouter, BackgroundTasks, HTTPException, UploadFile, status

from app.api.background import create_ingestion_job, run_ingestion_job
from app.api.deps import ConnDep, LoaderRegistryDep
from app.core.config import settings
from app.repositories import IngestionJobRepository
from app.schemas import UploadAccepted, UploadStatus

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/documents", tags=["documents"])


@router.post("/upload", status_code=status.HTTP_202_ACCEPTED, response_model=UploadAccepted)
def upload_document(file: UploadFile, background_tasks: BackgroundTasks, loaders: LoaderRegistryDep) -> UploadAccepted:
    """Accept a document and ingest it in the background.

    Supports PDF, Word (`.docx`), HTML, Markdown and plain text files.

    Returns 202 with a `job_id` before ingestion finishes. Use it with
    `GET /documents/uploads/{job_id}` to see whether the upload succeeded. Uploading
    new content under an existing file name replaces that document.

    Returns 400 for empty files, 413 for files over the size limit and 415 for
    unsupported files, or if the content does not match the file extension.
    """
    extension = PurePath(file.filename or "").suffix.lower()
    if extension not in loaders.supported_extensions:
        logger.warning("Upload rejected, unsupported extension, file=%r", file.filename)
        raise HTTPException(
            status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            f"Supported types: {', '.join(sorted(loaders.supported_extensions))}",
        )

    if "\x00" in file.filename:
        logger.warning("Upload rejected, invalid file name %r", file.filename)
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "The file name is invalid")

    data = file.file.read(settings.max_upload_bytes + 1)
    if len(data) > settings.max_upload_bytes:
        logger.warning("Upload rejected, file=%r is over %d bytes", file.filename, settings.max_upload_bytes)
        raise HTTPException(status.HTTP_413_CONTENT_TOO_LARGE, "File too large")
    if not data:
        logger.warning("Upload rejected, file=%r is empty", file.filename)
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "The file is empty")
    if not loaders.for_file(file.filename).accepts(data):
        logger.warning("Upload rejected, content of file=%r does not match its extension", file.filename)
        raise HTTPException(status.HTTP_415_UNSUPPORTED_MEDIA_TYPE, f"The file is not a valid {extension} file")

    job_id = create_ingestion_job(file.filename)
    logger.info("Upload accepted, job=%s, file=%r, size=%d bytes", job_id, file.filename, len(data))
    background_tasks.add_task(run_ingestion_job, job_id, file.filename, data)
    return UploadAccepted(job_id=job_id, file_name=file.filename)


@router.get("/uploads/{job_id}", response_model=UploadStatus)
def get_upload_status(job_id: UUID, conn: ConnDep) -> UploadStatus:
    """Return the progress or outcome of an upload.

    `status` is `processing`, `completed` or `failed`. If it failed, `error` says why.

    Returns 404 if the job does not exist.
    """
    job = IngestionJobRepository(conn).find(job_id)
    if job is None:
        logger.warning("Upload status requested for unknown job %s", job_id)
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Upload not found")
    return UploadStatus.model_validate(job)
