"""add document hash and chunk embedding model.

Revision ID: 7bd1f03ee95b
Revises: 7f68b56386c0
Create Date: 2026-12-15 04:50:45.402078

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '7bd1f03ee95b'
down_revision: Union[str, Sequence[str], None] = '7f68b56386c0'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Add a unique content hash to documents and the embedding model name to chunks."""
    op.execute("ALTER TABLE documents ADD COLUMN content_hash TEXT")
    op.execute("CREATE UNIQUE INDEX documents_content_hash_key ON documents (content_hash)")
    op.execute("ALTER TABLE chunks ADD COLUMN embedding_model TEXT NOT NULL DEFAULT 'nomic-embed-text'")
    op.execute("ALTER TABLE chunks ALTER COLUMN embedding_model DROP DEFAULT")


def downgrade() -> None:
    """Remove the content hash and embedding model columns."""
    op.execute("ALTER TABLE chunks DROP COLUMN embedding_model")
    op.execute("DROP INDEX documents_content_hash_key")
    op.execute("ALTER TABLE documents DROP COLUMN content_hash")
