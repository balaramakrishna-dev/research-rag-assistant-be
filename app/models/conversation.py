"""Domain models for conversations."""

from dataclasses import dataclass
from datetime import datetime
from uuid import UUID


@dataclass(frozen=True, slots=True)
class SourceReference:
    """Where a cited passage came from, kept even if the document is later replaced."""

    source_id: str
    document_id: int
    file_name: str
    section: str | None
    pages: list[int]


@dataclass(frozen=True, slots=True)
class ConversationTurn:
    """One question and its answer."""

    question: str
    answer: str
    answered: bool
    sources: list[SourceReference]
    created_at: datetime


@dataclass(frozen=True, slots=True)
class Conversation:
    """A conversation and its turns, oldest first.

    ``is_new`` is True until the first turn has been saved.
    """

    conversation_id: UUID
    turns: list[ConversationTurn]
    is_new: bool = False
