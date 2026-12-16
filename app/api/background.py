"""Background ingestion of uploaded files, tracked as ingestion jobs."""

import logging
from uuid import UUID

from psycopg import OperationalError
from psycopg.errors import UndefinedTable, UniqueViolation

from app.api.deps import build_ingestion_service
from app.core.exceptions import DocumentError, ServiceUnavailableError
from app.db.session import pool
from app.repositories import IngestionJobRepository

logger = logging.getLogger(__name__)


def create_ingestion_job(file_name: str) -> UUID:
    """Create a job and commit it at once, so the background task can update it."""
    with pool.connection() as conn:
        return IngestionJobRepository(conn).create(file_name)


def run_ingestion_job(job_id: UUID, file_name: str, data: bytes) -> None:
    """Ingest an uploaded file and record the outcome on its job.

    Runs after the response has been sent, so failures are logged and saved on the
    job instead of raised. The document and the job's success are committed
    together, so a completed job always has its document stored.

    Args:
        job_id: Job created for the upload.
        file_name: Original name of the uploaded file.
        data: Raw file content.
    """
    logger.info("Ingestion job %s started for %r", job_id, file_name)
    try:
        with pool.connection() as conn:
            result = build_ingestion_service(conn).ingest(file_name, data)
            IngestionJobRepository(conn).mark_completed(
                job_id, result.document_id, result.chunk_count, result.skipped
            )
    except Exception as exc:
        _record_failure(job_id, exc)
    else:
        logger.info("Ingestion job %s completed: %s", job_id, result)


def fail_interrupted_jobs() -> None:
    """Mark jobs left unfinished by the previous run as failed.

    Call once at startup. This assumes a single server process: with several, one
    starting up would also fail jobs the others are still running.

    Raises:
        UndefinedTable: If the database migrations have not been applied.
    """
    try:
        with pool.connection() as conn:
            count = IngestionJobRepository(conn).fail_unfinished(
                "The server restarted before processing finished. Upload the file again."
            )
    except UndefinedTable:
        logger.critical("The ingestion_jobs table is missing. Run: alembic upgrade head")
        raise
    if count:
        logger.warning("Marked %d interrupted ingestion jobs as failed", count)


def _record_failure(job_id: UUID, exc: Exception) -> None:
    """Log a failure and save a user-safe reason on the job."""
    reason = _public_reason(exc)
    if reason is None:
        logger.error("Ingestion job %s failed unexpectedly", job_id, exc_info=exc)
        reason = "Internal server error"
    else:
        logger.error("Ingestion job %s failed: %s: %s", job_id, type(exc).__name__, exc)

    try:
        with pool.connection() as conn:
            IngestionJobRepository(conn).mark_failed(job_id, reason)
    except Exception:
        logger.exception("Could not save the failure of ingestion job %s", job_id)


def _public_reason(exc: Exception) -> str | None:
    """Return a reason that is safe to show to users, or None for an unexpected error."""
    match exc:
        case DocumentError():
            return str(exc)
        case ServiceUnavailableError():
            return exc.public_message
        case UniqueViolation():
            return "Another upload stored the same file first."
        case OperationalError():
            return "The database is unavailable. Try again later."
        case _:
            return None
