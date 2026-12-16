"""add ingestion jobs.

Revision ID: c41a7e9d2b60
Revises: 99122dac3389
Create Date: 2026-12-16 06:40:00.000000

"""
from typing import Sequence, Union

from alembic import op


revision: str = "c41a7e9d2b60"
down_revision: Union[str, Sequence[str], None] = "99122dac3389"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Add a table that records the outcome of each upload."""
    op.execute("""
        CREATE TABLE ingestion_jobs (
            id           UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            file_name    TEXT NOT NULL,
            status       TEXT NOT NULL DEFAULT 'processing'
                         CHECK (status IN ('processing', 'completed', 'failed')),
            document_id  INT REFERENCES documents(id) ON DELETE SET NULL,
            chunk_count  INT,
            skipped      BOOLEAN NOT NULL DEFAULT false,
            error        TEXT,
            created_at   TIMESTAMPTZ NOT NULL DEFAULT now(),
            finished_at  TIMESTAMPTZ
        )
    """)
    op.execute("CREATE INDEX ingestion_jobs_document_id_idx ON ingestion_jobs (document_id)")


def downgrade() -> None:
    """Drop the upload history."""
    op.execute("DROP TABLE ingestion_jobs")
