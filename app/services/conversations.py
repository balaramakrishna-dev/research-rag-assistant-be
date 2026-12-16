"""Conversation memory: loads earlier turns and saves new ones."""

import logging
from uuid import UUID, uuid4

from psycopg import Error as DatabaseError

from app.core.exceptions import NotFoundError
from app.models import Answer, Conversation, SourceReference
from app.repositories import ConversationRepositoryFactory

logger = logging.getLogger(__name__)


class ConversationService:
    """Manages stored conversations."""

    def __init__(self, open_conversations: ConversationRepositoryFactory, history_turns: int) -> None:
        """Store the repository factory and how much history to remember.

        Args:
            open_conversations: Opens a conversation repository.
            history_turns: How many recent turns to load when continuing a conversation.
        """
        self._open_conversations = open_conversations
        self._history_turns = history_turns

    def start_or_resume(self, conversation_id: UUID | None) -> Conversation:
        """Return a new conversation, or a stored one with its recent turns.

        A new conversation is not stored until its first answer is saved.

        Raises:
            NotFoundError: If the given conversation does not exist.
        """
        if conversation_id is None:
            return Conversation(uuid4(), turns=[], is_new=True)
        return self._read(conversation_id, last=self._history_turns)

    def get(self, conversation_id: UUID) -> Conversation:
        """Return a conversation with all of its turns.

        Raises:
            NotFoundError: If the conversation does not exist.
        """
        return self._read(conversation_id, last=None)

    def delete(self, conversation_id: UUID) -> None:
        """Delete a conversation.

        Raises:
            NotFoundError: If the conversation does not exist.
        """
        with self._open_conversations() as conversations:
            if not conversations.delete(conversation_id):
                raise NotFoundError("Conversation not found")
        logger.info("Deleted conversation %s", conversation_id)

    def save_answer(self, conversation: Conversation, question: str, answer: Answer) -> UUID | None:
        """Save an answer to its conversation.

        Failures are logged, not raised, so that a finished answer is never lost
        because it could not be saved.

        Returns:
            The conversation's ID, or None if the answer could not be saved.
        """
        sources = [
            SourceReference(p.source_id, p.document_id, p.file_name, p.section, list(p.pages)) for p in answer.sources
        ]
        try:
            with self._open_conversations() as conversations:
                if conversation.is_new:
                    conversations.create(conversation.conversation_id)
                conversations.add_turn(
                    conversation.conversation_id, question, answer.text, answer.answered, sources
                )
        except DatabaseError as exc:
            logger.error(
                "Could not save to conversation %s: %s: %s", conversation.conversation_id, type(exc).__name__, exc
            )
            return None
        logger.info("Saved answer to conversation %s", conversation.conversation_id)
        return conversation.conversation_id

    def _read(self, conversation_id: UUID, last: int | None) -> Conversation:
        """Read a conversation and its most recent turns, or all of them if ``last`` is None."""
        with self._open_conversations() as conversations:
            if not conversations.exists(conversation_id):
                raise NotFoundError("Conversation not found")
            return Conversation(conversation_id, conversations.list_turns(conversation_id, last))
