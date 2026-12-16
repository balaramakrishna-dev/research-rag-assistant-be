"""Search endpoint."""

import logging

from fastapi import APIRouter

from app.api.deps import SearchServiceDep
from app.models import SearchFilters
from app.schemas import SearchHit, SearchRequest, SearchResponse

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/search", tags=["search"])

@router.post("", response_model=SearchResponse)
def search(request: SearchRequest, service: SearchServiceDep) -> SearchResponse:
    """Search document chunks with hybrid (vector and keyword) search.

    Results are reranked by relevance, best first. Pass `document_ids` to limit the
    search to specific documents. Set `rewrite` to also search with a version of the
    query rewritten by the LLM. If rewriting fails, only the original query is used.
    """
    filters = (
        SearchFilters(document_ids=tuple(request.document_ids))
        if request.document_ids
        else None
    )
    logger.info(
        "Search requested, query=%r, limit=%d, document_ids=%s, rewrite=%s",
        request.query, request.limit, request.document_ids, request.rewrite,
    )
    result = service.search(
        request.query,
        limit=request.limit,
        filters=filters,
        rewrite=request.rewrite,
    )
    return SearchResponse(
        query=request.query,
        rewritten_query=result.rewritten_query,
        hits=[
            SearchHit(
                chunk_id=h.chunk_id,
                document_id=h.document_id,
                page_number=h.page_number,
                section=h.section,
                content=h.content,
                score=h.score,
            )
            for h in result.hits
        ],
    )
