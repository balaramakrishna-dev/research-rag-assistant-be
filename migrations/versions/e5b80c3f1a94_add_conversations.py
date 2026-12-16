"""add conversations.

Revision ID: e5b80c3f1a94
Revises: c41a7e9d2b60
Create Date: 2026-12-16 08:00:00.000000

"""
from typing import Sequence, Union

from alembic import op


revision: str = "e5b80c3f1a94"
down_revision: Union[str, Sequence[str], None] = "c41a7e9d2b60"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Add conversations and the questions and answers they contain."""
    op.execute("""
        CREATE TABLE conversations (
            id          UUID PRIMARY KEY,
            created_at  TIMESTAMPTZ NOT NULL DEFAULT now()
        )
    """)
    op.execute("""
        CREATE TABLE conversation_turns (
            id               BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
            conversation_id  UUID NOT NULL REFERENCES conversations(id) ON DELETE CASCADE,
            question         TEXT NOT NULL,
            answer           TEXT NOT NULL,
            answered         BOOLEAN NOT NULL,
            sources          JSONB NOT NULL,
            created_at       TIMESTAMPTZ NOT NULL DEFAULT now()
        )
    """)
    op.execute("CREATE INDEX conversation_turns_conversation_id_idx ON conversation_turns (conversation_id, id)")


def downgrade() -> None:
    """Drop every stored conversation."""
    op.execute("DROP TABLE conversation_turns")
    op.execute("DROP TABLE conversations")
