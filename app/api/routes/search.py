from fastapi import APIRouter

from app.api.deps import SearchServiceDep
from app.schemas.search import SearchHit, SearchRequest, SearchResponse

router = APIRouter(prefix="/search", tags=["search"])

@router.post("", response_model=SearchResponse)
def search(request: SearchRequest, service: SearchServiceDep) -> SearchResponse:
    hits = service.search(request.query, limit=request.limit)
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