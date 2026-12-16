"""Endpoints for reading and deleting conversations."""

import logging
from uuid import UUID

from fastapi import APIRouter, status

from app.api.deps import ConversationServiceDep
from app.schemas import ConversationResponse

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/conversations", tags=["conversations"])


@router.get("/{conversation_id}", response_model=ConversationResponse)
def get_conversation(conversation_id: UUID, service: ConversationServiceDep) -> ConversationResponse:
    """Return every question and answer in a conversation, oldest first.

    Start or continue a conversation with `POST /answers`. Returns 404 if the
    conversation does not exist.
    """
    logger.debug("Conversation requested, id=%s", conversation_id)
    return ConversationResponse.model_validate(service.get(conversation_id))


@router.delete("/{conversation_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_conversation(conversation_id: UUID, service: ConversationServiceDep) -> None:
    """Delete a conversation and everything in it. Returns 404 if it does not exist."""
    logger.debug("Conversation deletion requested, id=%s", conversation_id)
    service.delete(conversation_id)
