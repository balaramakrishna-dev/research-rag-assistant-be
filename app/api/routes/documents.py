"""Document upload endpoint."""

import logging
from pathlib import Path

from fastapi import APIRouter, BackgroundTasks, HTTPException, UploadFile, status
from psycopg.errors import UniqueViolation

from app.api.deps import LoaderRegistryDep, build_ingestion_service
from app.core.config import settings
from app.core.exceptions import AppError
from app.db.session import pool
from app.schemas import UploadAccepted

logger = logging.getLogger(__name__)

_PDF_SIGNATURE = b"%PDF-"
_PDF_SIGNATURE_WINDOW = 1024  # PDF readers accept a signature anywhere in the first 1024 bytes.

router = APIRouter(prefix="/documents", tags=["documents"])


def _ingest_in_background(file_name: str, data: bytes) -> None:
    """Ingest an uploaded file after the response has been sent.

    Failures are logged, not raised, since there is no client left to notify.
    """
    try:
        with pool.connection() as conn:
            result = build_ingestion_service(conn).ingest(file_name, data)
        logger.info("Background ingestion finished for %r: %s", file_name, result)
    except AppError as exc:
        logger.error("Background ingestion failed for %r: %s: %s", file_name, type(exc).__name__, exc)
    except UniqueViolation:
        logger.warning("Ingestion of %r stopped, another upload stored the same file first", file_name)
    except Exception:
        logger.exception("Background ingestion failed for %r", file_name)


@router.post("/upload", status_code=status.HTTP_202_ACCEPTED, response_model=UploadAccepted)
def upload_document(file: UploadFile, background_tasks: BackgroundTasks, loaders: LoaderRegistryDep) -> UploadAccepted:
    """Accept a PDF and ingest it in the background.

    Returns 202 before ingestion finishes, so a later failure appears only in the
    server logs. Uploading new content under an existing file name replaces that
    document.

    Returns 400 for empty files, 413 for files over the size limit and 415 for files
    that are not PDFs.
    """
    if file.content_type != "application/pdf" or not file.filename:
        logger.warning("Upload rejected, file=%r, content_type=%r", file.filename, file.content_type)
        raise HTTPException(status.HTTP_415_UNSUPPORTED_MEDIA_TYPE, "Only PDF files are supported")
    
    if not file.filename or Path(file.filename).suffix.lower() not in loaders.supported_extensions:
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
    if _PDF_SIGNATURE not in data[:_PDF_SIGNATURE_WINDOW]:
        logger.warning("Upload rejected, file=%r is not a PDF", file.filename)
        raise HTTPException(status.HTTP_415_UNSUPPORTED_MEDIA_TYPE, "The file is not a valid PDF")

    logger.info("Upload accepted, file=%r, size=%d bytes", file.filename, len(data))
    background_tasks.add_task(_ingest_in_background, file.filename, data)
    return UploadAccepted(file_name=file.filename)
