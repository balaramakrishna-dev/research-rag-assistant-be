"""Hybrid search: vector and keyword search, fused and reranked."""

from dataclasses import replace

from app.models import ChunkHit, SearchFilters
from app.repositories import ChunkRepository
from app.services.interfaces import Embedder, Reranker

RRF_K = 60


def reciprocal_rank_fusion(*ranked_lists: list[ChunkHit], k: int = RRF_K) -> list[ChunkHit]:
    """Merge ranked lists using rank positions: score = Σ 1 / (k + rank).

    Ranks are used because vector and BM25 scores are on different scales. Chunks
    that appear in several lists accumulate a higher score.

    Args:
        *ranked_lists: Hit lists, each sorted best first.
        k: Smoothing constant. Higher values reduce the advantage of top ranks.

    Returns:
        Unique hits with their fused scores, best first.
    """
    scores: dict[int, float] = {}
    hits: dict[int, ChunkHit] = {}
    for ranked in ranked_lists:
        for rank, hit in enumerate(ranked, start=1):
            scores[hit.chunk_id] = scores.get(hit.chunk_id, 0.0) + 1.0 / (k + rank)
            hits.setdefault(hit.chunk_id, hit)
    ordered = sorted(scores, key=scores.__getitem__, reverse=True)
    return [replace(hits[cid], score=scores[cid]) for cid in ordered]


class HybridSearchService:
    """Finds relevant chunks by combining vector search, BM25 and reranking."""

    def __init__(self, repo: ChunkRepository, embedder: Embedder, reranker: Reranker) -> None:
        """Store the collaborators used by each search."""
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
        """Return the chunks most relevant to a query.

        Args:
            query: The user's search query.
            limit: Maximum number of hits to return.
            candidates: How many hits to take from each search, and how many fused
                hits to rerank. Higher values can find more but are slower.
            filters: Optional restrictions on which documents to search.

        Returns:
            Reranked hits, best first.
        """
        query_embedding = self._embedder.embed_query(query)
        vector_hits = self._repo.vector_search(query_embedding, candidates, filters)
        keyword_hits = self._repo.keyword_search(query, candidates, filters)
        fused = reciprocal_rank_fusion(vector_hits, keyword_hits)[:candidates]
        return self._reranker.rerank(query, fused, limit)
