"""API schemas for conversations."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict

from app.schemas.answer import SourceLocation


class ConversationTurnResponse(BaseModel):
    """One question and its answer."""

    model_config = ConfigDict(from_attributes=True)

    question: str
    answer: str
    answered: bool
    sources: list[SourceLocation]
    created_at: datetime


class ConversationResponse(BaseModel):
    """A conversation and its turns, oldest first."""

    model_config = ConfigDict(from_attributes=True)

    conversation_id: UUID
    turns: list[ConversationTurnResponse]
