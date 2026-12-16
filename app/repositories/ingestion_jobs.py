"""Data access for the ``ingestion_jobs`` table."""

import logging
from uuid import UUID

from psycopg import Connection

from app.models import IngestionJob

logger = logging.getLogger(__name__)

_LOCK_KEY = "hashtextextended('ingestion_job:' || {id}::text, 0)"


class IngestionJobRepository:
    """Records the progress and outcome of uploads."""

    def __init__(self, conn: Connection) -> None:
        """Bind the repository to a connection. The caller owns the transaction."""
        self._conn = conn

    def create(self, file_name: str) -> UUID:
        """Insert a job with status ``processing`` and return its ID."""
        row = self._conn.execute(
            "INSERT INTO ingestion_jobs (file_name) VALUES (%s) RETURNING id",
            (file_name,),
        ).fetchone()
        logger.debug("Created ingestion job %s", row[0])
        return row[0]

    def find(self, job_id: UUID) -> IngestionJob | None:
        """Return a job, or None if it does not exist."""
        row = self._conn.execute(
            """
            SELECT id, file_name, status, document_id, chunk_count, skipped, error, created_at, finished_at
            FROM ingestion_jobs
            WHERE id = %s
            """,
            (job_id,),
        ).fetchone()
        logger.debug("Looked up ingestion job %s, found=%s", job_id, row is not None)
        return IngestionJob(*row) if row else None

    def lock(self, job_id: UUID) -> None:
        """Mark a job as being worked on until the current transaction ends.

        PostgreSQL releases the lock if the process dies, which is how
        ``fail_abandoned`` tells abandoned jobs from running ones.
        """
        self._conn.execute(f"SELECT pg_advisory_xact_lock({_LOCK_KEY.format(id='%s')})", (job_id,))
        logger.debug("Locked ingestion job %s", job_id)

    def mark_completed(self, job_id: UUID, document_id: int, chunk_count: int, skipped: bool) -> None:
        """Record that a file was stored, or skipped because it already was."""
        self._conn.execute(
            """
            UPDATE ingestion_jobs
            SET status = 'completed', document_id = %s, chunk_count = %s, skipped = %s, error = NULL,
                finished_at = now()
            WHERE id = %s
            """,
            (document_id, chunk_count, skipped, job_id),
        )
        logger.debug("Ingestion job %s completed", job_id)

    def mark_failed(self, job_id: UUID, error: str) -> None:
        """Record a failure. Users can see ``error``, so it must not hold internal details."""
        self._conn.execute(
            "UPDATE ingestion_jobs SET status = 'failed', error = %s, finished_at = now() WHERE id = %s",
            (error, job_id),
        )
        logger.debug("Ingestion job %s failed", job_id)

    def fail_abandoned(self, error: str) -> int:
        """Mark processing jobs that no process is working on as failed, and return how many there were."""
        count = self._conn.execute(
            f"""
            UPDATE ingestion_jobs
            SET status = 'failed', error = %s, finished_at = now()
            WHERE status = 'processing'
              AND id IN (
                  SELECT id
                  FROM (SELECT id FROM ingestion_jobs WHERE status = 'processing' OFFSET 0) AS unfinished
                  WHERE pg_try_advisory_xact_lock({_LOCK_KEY.format(id='id')})
              )
            """,
            (error,),
        ).rowcount
        logger.debug("Marked %d abandoned ingestion jobs as failed", count)
        return count
