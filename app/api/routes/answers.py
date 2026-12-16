"""Answer generation endpoint."""

import logging

from fastapi import APIRouter

from app.api.deps import AnswerServiceDep
from app.models import SearchFilters
from app.schemas import AnswerRequest, AnswerResponse, AnswerSource

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/answers", tags=["answers"])


@router.post("", response_model=AnswerResponse)
def create_answer(request: AnswerRequest, service: AnswerServiceDep) -> AnswerResponse:
    """Answer a question from the stored documents, with citations.

    Citations such as `[S1]` in the answer match `source_id` in `sources`. If the
    documents do not contain an answer, `answered` is false and `sources` is empty.

    Returns 503 if the language model or another required service is unavailable.
    """
    filters = SearchFilters(document_ids=tuple(request.document_ids)) if request.document_ids else None
    logger.info("Answer requested, question=%r, document_ids=%s", request.question, request.document_ids)
    answer = service.answer(request.question, filters=filters)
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
