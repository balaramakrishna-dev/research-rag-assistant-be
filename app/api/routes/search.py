"""Search endpoint."""

from fastapi import APIRouter

from app.api.deps import SearchServiceDep
from app.models import SearchFilters
from app.schemas import SearchHit, SearchRequest, SearchResponse

router = APIRouter(prefix="/search", tags=["search"])

@router.post("", response_model=SearchResponse)
def search(request: SearchRequest, service: SearchServiceDep) -> SearchResponse:
    """Search document chunks with hybrid (vector and keyword) search.

    Results are reranked by relevance, best first. Pass `document_ids` to limit the
    search to specific documents.
    """
    filters = (
        SearchFilters(document_ids=tuple(request.document_ids))
        if request.document_ids
        else None
    )
    hits = service.search(request.query, limit=request.limit, filters=filters)
    return SearchResponse(
        query=request.query,
        hits=[
            SearchHit(
                chunk_id=h.chunk_id,
                document_id=h.document_id,
                page_number=h.page_number,
                section=h.section,
                content=h.content,
                score=h.score,
            )
            for h in hits
        ],
    )
