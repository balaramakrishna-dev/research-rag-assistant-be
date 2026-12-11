from dataclasses import replace

from app.models.chunk import ChunkHit, SearchFilters
from app.repositories.chunks import ChunkRepository
from app.services.interfaces import Embedder, Reranker

RRF_K = 60


def reciprocal_rank_fusion(*ranked_lists: list[ChunkHit], k: int = RRF_K) -> list[ChunkHit]:
    """Fuse ranked lists by rank position: score = Σ 1 / (k + rank)."""
    scores: dict[int, float] = {}
    hits: dict[int, ChunkHit] = {}
    for ranked in ranked_lists:
        for rank, hit in enumerate(ranked, start=1):
            scores[hit.chunk_id] = scores.get(hit.chunk_id, 0.0) + 1.0 / (k + rank)
            hits.setdefault(hit.chunk_id, hit)
    ordered = sorted(scores, key=scores.__getitem__, reverse=True)
    return [replace(hits[cid], score=scores[cid]) for cid in ordered]


class HybridSearchService:
    def __init__(self, repo: ChunkRepository, embedder: Embedder, reranker: Reranker) -> None:
        self._repo = repo
        self._embedder = embedder
        self._reranker = reranker

    def search(
        self,
        query: str,
        limit: int = 5,
        candidates: int = 20,
        filters: SearchFilters | None = None,
    ) -> list[ChunkHit]:
        query_embedding = self._embedder.embed_query(query)
        vector_hits = self._repo.vector_search(query_embedding, candidates, filters)
        keyword_hits = self._repo.keyword_search(query, candidates, filters)
        fused = reciprocal_rank_fusion(vector_hits, keyword_hits)[:candidates]
        return self._reranker.rerank(query, fused, limit)