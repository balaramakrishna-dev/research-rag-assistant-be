from fastapi import APIRouter

from app.api.deps import SearchServiceDep
from app.schemas.search import SearchHit, SearchRequest, SearchResponse
from app.models.chunk import SearchFilters

router = APIRouter(prefix="/search", tags=["search"])

@router.post("", response_model=SearchResponse)
def search(request: SearchRequest, service: SearchServiceDep) -> SearchResponse:
    def search(request: SearchRequest, service: SearchServiceDep) -> SearchResponse:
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
                content=h.content,
                score=h.score,
            )
            for h in hits
        ],
    )