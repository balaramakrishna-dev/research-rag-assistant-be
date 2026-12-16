"""enforce not null on core columns.

Revision ID: 7f68b56386c0
Revises: 5366f616c484
Create Date: 2026-12-15 04:46:18.499410

"""
from typing import Sequence, Union

from alembic import op


revision: str = "7f68b56386c0"
down_revision: Union[str, Sequence[str], None] = "5366f616c484"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Every document has a timestamp; every chunk belongs to a document and has an embedding."""
    op.execute("ALTER TABLE documents ALTER COLUMN created_at SET NOT NULL")
    op.execute("ALTER TABLE chunks ALTER COLUMN document_id SET NOT NULL")
    op.execute("ALTER TABLE chunks ALTER COLUMN embedding SET NOT NULL")


def downgrade() -> None:
    """Relax the constraints back to the baseline."""
    op.execute("ALTER TABLE chunks ALTER COLUMN embedding DROP NOT NULL")
    op.execute("ALTER TABLE chunks ALTER COLUMN document_id DROP NOT NULL")
    op.execute("ALTER TABLE documents ALTER COLUMN created_at DROP NOT NULL")