"""Hybrid search: vector and keyword search, fused and reranked."""

import logging
import time
from dataclasses import replace

from app.models import ChunkHit, SearchFilters, SearchResult
from app.repositories import ChunkRepositoryFactory
from app.services.interfaces import Embedder, QueryRewriter, Reranker

logger = logging.getLogger(__name__)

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
    logger.debug("Fused %d lists into %d unique hits", len(ranked_lists), len(hits))
    ordered = sorted(scores, key=scores.__getitem__, reverse=True)
    return [replace(hits[cid], score=scores[cid]) for cid in ordered]


class HybridSearchService:
    """Finds relevant chunks by combining vector search, BM25 and reranking.

    A database connection is held only while querying, not while models run.
    """

    def __init__(
        self,
        open_chunks: ChunkRepositoryFactory,
        embedder: Embedder,
        reranker: Reranker,
        rewriter: QueryRewriter,
    ) -> None:
        """Store the collaborators used by each search."""
        self._open_chunks = open_chunks
        self._embedder = embedder
        self._reranker = reranker
        self._rewriter = rewriter

    def search(
        self,
        query: str,
        limit: int = 5,
        candidates: int = 20,
        filters: SearchFilters | None = None,
        rewrite: bool = False,
    ) -> SearchResult:
        """Return the chunks most relevant to a query.

        With ``rewrite``, both the original and the rewritten query are searched, and
        hits are reranked against the original. A poor rewrite can then add weak
        candidates but not replace the user's question.

        Args:
            query: The user's search query.
            limit: Maximum number of hits to return.
            candidates: How many hits to take from each search, and how many fused
                hits to rerank. Higher values can find more but are slower.
            filters: Optional restrictions on which documents to search.
            rewrite: Whether to also search with an LLM-rewritten query.

        Returns:
            Reranked hits, best first, and the rewritten query if one was used.
        """
        started = time.perf_counter()
        rewritten = self._rewriter.rewrite(query) if rewrite else None
        queries = [query, rewritten] if rewritten else [query]

        embeddings = [self._embedder.embed_query(text) for text in queries]

        ranked_lists: list[list[ChunkHit]] = []
        with self._open_chunks() as chunks:
            for text, embedding in zip(queries, embeddings, strict=True):
                ranked_lists.append(chunks.vector_search(embedding, candidates, filters))
                ranked_lists.append(chunks.keyword_search(text, candidates, filters))

        fused = reciprocal_rank_fusion(*ranked_lists)[:candidates]
        hits = self._reranker.rerank(query, fused, limit)
        logger.info("Search found %d hits from %d candidates in %.1fs", len(hits), len(fused), time.perf_counter() - started)
        return SearchResult(hits, rewritten)
