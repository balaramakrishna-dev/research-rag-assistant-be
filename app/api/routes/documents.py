import logging
from pathlib import Path

from fastapi import APIRouter, BackgroundTasks, HTTPException, UploadFile, status

from app.api.deps import LoaderRegistryDep, build_ingestion_service
from app.api.deps import build_ingestion_service
from app.core.config import settings
from app.db.session import pool
from app.schemas.document import UploadAccepted

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/documents", tags=["documents"])


def _ingest_in_background(file_name: str, data: bytes) -> None:
    try:
        with pool.connection() as conn:
            result = build_ingestion_service(conn).ingest_pdf(file_name, data)
        logger.info("Ingested %s: %s", file_name, result)
    except Exception:
        logger.exception("Ingestion failed for %s", file_name)


@router.post("/upload", status_code=status.HTTP_202_ACCEPTED, response_model=UploadAccepted)
def upload_document(file: UploadFile, background_tasks: BackgroundTasks, loaders: LoaderRegistryDep) -> UploadAccepted:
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