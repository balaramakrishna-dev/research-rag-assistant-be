"""Answer generation endpoint."""

import logging

from fastapi import APIRouter, HTTPException, status

from app.api.deps import AnswerServiceDep
from app.models import SearchFilters
from app.schemas import AnswerRequest, AnswerResponse, AnswerSource
from app.services import LanguageModelError

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/answers", tags=["answers"])


@router.post("", response_model=AnswerResponse)
def create_answer(request: AnswerRequest, service: AnswerServiceDep) -> AnswerResponse:
    """Answer a question from the stored documents, with citations.

    Citations such as `[S1]` in the answer match `source_id` in `sources`. If the
    documents do not contain an answer, `answered` is false and `sources` is empty.

    Returns 503 if the language model is unavailable.
    """
    filters = SearchFilters(document_ids=tuple(request.document_ids)) if request.document_ids else None
    try:
        answer = service.answer(request.question, filters=filters)
    except LanguageModelError as exc:
        logger.error("Answer generation failed: %s", exc)
        raise HTTPException(
            status.HTTP_503_SERVICE_UNAVAILABLE,
            "The language model is unavailable. Try again later.",
        ) from exc
    return AnswerResponse(
        question=request.question,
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
    )
