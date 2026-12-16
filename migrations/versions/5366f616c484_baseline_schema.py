"""baseline schema.

Revision ID: 5366f616c484
Revises:
Create Date: 2026-12-15 04:37:28.606722

"""
from typing import Sequence, Union

from alembic import op


revision: str = "5366f616c484"
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Create the schema that existed before Alembic was introduced."""
    op.execute("CREATE EXTENSION IF NOT EXISTS vector")
    op.execute("CREATE EXTENSION IF NOT EXISTS pg_search")
    op.execute("""
        CREATE TABLE IF NOT EXISTS documents (
            id          SERIAL PRIMARY KEY,
            title       TEXT NOT NULL,
            file_name   TEXT NOT NULL UNIQUE,
            created_at  TIMESTAMPTZ NOT NULL DEFAULT now()
        )
    """)
    op.execute("""
        CREATE TABLE IF NOT EXISTS chunks (
            id           SERIAL PRIMARY KEY,
            document_id  INT REFERENCES documents(id) ON DELETE CASCADE,
            chunk_index  INT NOT NULL,
            page_number  INT NOT NULL,
            content      TEXT NOT NULL,
            embedding    vector(768)
        )
    """)
    op.execute("""
        CREATE INDEX IF NOT EXISTS chunks_embedding_idx
        ON chunks USING hnsw (embedding vector_cosine_ops)
    """)
    op.execute("""
        CREATE INDEX IF NOT EXISTS chunks_bm25_idx
        ON chunks USING bm25 (id, content) WITH (key_field = 'id')
    """)


def downgrade() -> None:
    """Drop everything the baseline created."""
    op.execute("DROP TABLE IF EXISTS chunks")
    op.execute("DROP TABLE IF EXISTS documents")