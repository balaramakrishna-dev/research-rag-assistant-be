"""Data access for the ``conversations`` and ``conversation_turns`` tables."""

import logging
from collections.abc import Callable
from contextlib import AbstractContextManager
from dataclasses import asdict
from uuid import UUID

from psycopg import Connection
from psycopg.types.json import Jsonb

from app.models import ConversationTurn, SourceReference

logger = logging.getLogger(__name__)


class ConversationRepository:
    """Stores conversations and their questions and answers."""

    def __init__(self, conn: Connection) -> None:
        """Bind the repository to a connection. The caller owns the transaction."""
        self._conn = conn

    def create(self, conversation_id: UUID) -> None:
        """Insert an empty conversation."""
        self._conn.execute("INSERT INTO conversations (id) VALUES (%s)", (conversation_id,))
        logger.debug("Created conversation %s", conversation_id)

    def exists(self, conversation_id: UUID) -> bool:
        """Return whether the conversation is stored."""
        row = self._conn.execute("SELECT 1 FROM conversations WHERE id = %s", (conversation_id,)).fetchone()
        return row is not None

    def delete(self, conversation_id: UUID) -> bool:
        """Delete a conversation and its turns. Return False if it did not exist."""
        deleted = self._conn.execute("DELETE FROM conversations WHERE id = %s", (conversation_id,)).rowcount > 0
        logger.debug("Deleted conversation %s, existed=%s", conversation_id, deleted)
        return deleted

    def add_turn(
        self,
        conversation_id: UUID,
        question: str,
        answer: str,
        answered: bool,
        sources: list[SourceReference],
    ) -> None:
        """Append a question and its answer to a conversation."""
        self._conn.execute(
            """
            INSERT INTO conversation_turns (conversation_id, question, answer, answered, sources)
            VALUES (%s, %s, %s, %s, %s)
            """,
            (conversation_id, question, answer, answered, Jsonb([asdict(source) for source in sources])),
        )
        logger.debug("Added a turn to conversation %s", conversation_id)

    def list_turns(self, conversation_id: UUID, last: int | None = None) -> list[ConversationTurn]:
        """Return a conversation's turns, oldest first.

        Args:
            conversation_id: Conversation to read.
            last: Return only this many of the most recent turns, or all if None.
        """
        rows = self._conn.execute(
            """
            SELECT question, answer, answered, sources, created_at
            FROM conversation_turns
            WHERE conversation_id = %s
            ORDER BY id DESC
            LIMIT %s
            """,
            (conversation_id, last),
        ).fetchall()
        logger.debug("Read %d turns of conversation %s", len(rows), conversation_id)
        return [
            ConversationTurn(question, answer, answered, [SourceReference(**s) for s in sources], created_at)
            for question, answer, answered, sources, created_at in reversed(rows)
        ]


# Opens a repository whose database connection is held only inside the ``with`` block.
ConversationRepositoryFactory = Callable[[], AbstractContextManager[ConversationRepository]]
