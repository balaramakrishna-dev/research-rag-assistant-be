"""add chunk section.

Revision ID: 99122dac3389
Revises: 7bd1f03ee95b
Create Date: 2026-12-15 19:45:04.107923

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '99122dac3389'
down_revision: Union[str, Sequence[str], None] = '7bd1f03ee95b'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Add the section heading each chunk belongs to. NULL means no heading was found."""
    op.execute("ALTER TABLE chunks ADD COLUMN section TEXT")


def downgrade() -> None:
    """Remove the section column."""
    op.execute("ALTER TABLE chunks DROP COLUMN section")
