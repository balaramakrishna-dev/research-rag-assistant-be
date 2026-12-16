"""Answer generation endpoints."""

import logging
from collections.abc import AsyncIterator
from uuid import UUID

from fastapi import APIRouter
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from app.api.deps import AnswerServiceDep, ConversationServiceDep
from app.core.exceptions import ServiceUnavailableError
from app.models import Answer, AnswerDelta, Conversation, Passage, SearchFilters
from app.schemas import (
    AnswerRequest,
    AnswerResponse,
    AnswerSource,
    AnswerStreamDelta,
    AnswerStreamError,
    AnswerWarning,
)
from app.services import AnswerService, ConversationService

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/answers", tags=["answers"])


@router.post("", response_model=AnswerResponse)
async def create_answer(
    request: AnswerRequest, service: AnswerServiceDep, conversations: ConversationServiceDep
) -> AnswerResponse:
    """Answer a question from the stored documents, with citations.

    Citations such as `[S1]` in the answer match `source_id` in `sources`. If the
    documents do not contain an answer, `answered` is false and `sources` is empty.
    `warnings` lists cited sentences with numbers or names that their sources lack.

    To ask a follow-up, send the returned `conversation_id` with the next question.
    `document_ids` is not remembered, so send it each time.

    Returns 404 if the conversation does not exist, and 503 if the language model or
    another required service is unavailable.
    """
    logger.info("Answer requested, question=%r, document_ids=%s", request.question, request.document_ids)
    conversation = await run_in_threadpool(conversations.start_or_resume, request.conversation_id)
    answer = await service.answer(request.question, _to_filters(request), conversation.turns)
    saved_id = await run_in_threadpool(conversations.save_answer, conversation, request.question, answer)
    return _to_response(request.question, answer, saved_id)


@router.post(
    "/stream",
    response_class=StreamingResponse,
    responses={200: {"content": {"text/event-stream": {}}, "description": "Server-sent events"}},
)
async def stream_answer(
    request: AnswerRequest, service: AnswerServiceDep, conversations: ConversationServiceDep
) -> StreamingResponse:
    """Answer a question, sending the text while it is being written.

    The response is a stream of server-sent events, each with JSON data:

    - `delta`: the next piece of the answer, in `text`.
    - `done`: the last event, with the same fields as `POST /answers`. Its `answer`
      is the final text, so show it in place of the pieces.
    - `error`: sent instead of `done` if the language model fails, with the reason
      in `detail`.

    Follow-ups work as in `POST /answers`. An answer is saved to its conversation only
    if it finishes.

    Returns 404 if the conversation does not exist, and 503 if search is unavailable.
    """
    logger.info("Streamed answer requested, question=%r, document_ids=%s", request.question, request.document_ids)
    conversation = await run_in_threadpool(conversations.start_or_resume, request.conversation_id)
    passages = await service.find_passages(request.question, _to_filters(request), conversation.turns)
    return StreamingResponse(
        _event_stream(service, conversations, conversation, request.question, passages),
        media_type="text/event-stream",
        # Stop browsers caching the stream and nginx holding it back until it ends.
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


async def _event_stream(
    service: AnswerService,
    conversations: ConversationService,
    conversation: Conversation,
    question: str,
    passages: list[Passage],
) -> AsyncIterator[str]:
    """Yield an answer as server-sent events and save it once it is complete.

    The 200 status has already been sent, so failures are reported as an event.
    """
    try:
        async for item in service.stream(question, passages, conversation.turns):
            match item:
                case AnswerDelta(text=text):
                    yield _event("delta", AnswerStreamDelta(text=text))
                case Answer():
                    saved_id = await run_in_threadpool(conversations.save_answer, conversation, question, item)
                    yield _event("done", _to_response(question, item, saved_id))
    except ServiceUnavailableError as exc:
        logger.error("Streamed answer failed: %s: %s", type(exc).__name__, exc)
        yield _event("error", AnswerStreamError(detail=exc.public_message))
    except Exception:
        logger.exception("Streamed answer failed unexpectedly")
        yield _event("error", AnswerStreamError(detail="Internal server error"))


def _event(name: str, data: BaseModel) -> str:
    """Format one server-sent event."""
    return f"event: {name}\ndata: {data.model_dump_json()}\n\n"


def _to_filters(request: AnswerRequest) -> SearchFilters | None:
    """Return the request's document filter, if it has one."""
    return SearchFilters(document_ids=tuple(request.document_ids)) if request.document_ids else None


def _to_response(question: str, answer: Answer, conversation_id: UUID | None) -> AnswerResponse:
    """Convert an answer to its API schema."""
    return AnswerResponse(
        question=question,
        answer=answer.text,
        answered=answer.answered,
        sources=[
            AnswerSource(
                source_id=s.source_id,
                document_id=s.document_id,
                file_name=s.file_name,
                section=s.section,
                pages=list(s.pages),
                content=s.content,
            )
            for s in answer.sources
        ],
        warnings=[
            AnswerWarning(sentence=w.sentence, source_ids=w.source_ids, missing=w.missing) for w in answer.warnings
        ],
        conversation_id=conversation_id,
    )
