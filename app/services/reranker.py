"""Reranking with a cross-encoder model."""

import logging
import time
from dataclasses import replace

from app.core.exceptions import RerankerError
from app.models import ChunkHit

logger = logging.getLogger(__name__)


class CrossEncoderReranker:
    """Reranks hits by scoring each query and chunk together.

    This is more accurate than comparing separate embeddings but slower, so it runs
    only on a short list of candidates.
    """

    def __init__(self, model: str) -> None:
        """Load the model, downloading it on first use.

        Args:
            model: Hugging Face name of the cross-encoder.

        Raises:
            RerankerError: If the model cannot be downloaded or loaded.
        """
        # Imported here because it loads PyTorch, which takes several seconds.
        from sentence_transformers import CrossEncoder

        started = time.perf_counter()
        try:
            self._model = CrossEncoder(model)
        except Exception as exc:
            raise RerankerError(f"Could not load {model}: {exc}") from exc
        logger.info("Loaded reranker model in %.1fs", time.perf_counter() - started)

    def rerank(self, query: str, hits: list[ChunkHit], limit: int) -> list[ChunkHit]:
        """Score hits against the query and keep the best ones.

        Args:
            query: The user's search query.
            hits: Candidate chunks, in any order.
            limit: Maximum number of hits to return.

        Returns:
            Hits with their scores replaced by the model's, best first.

        Raises:
            RerankerError: If the model fails.
        """
        if not hits:
            return []
        started = time.perf_counter()
        try:
            scores = self._model.predict([(query, hit.content) for hit in hits])
        except Exception as exc:
            raise RerankerError(f"{type(exc).__name__}: {exc}") from exc
        rescored = [replace(hit, score=float(s)) for hit, s in zip(hits, scores)]
        rescored.sort(key=lambda h: h.score, reverse=True)
        logger.debug("Reranked %d hits in %.2fs, best score %.2f", len(hits), time.perf_counter() - started, rescored[0].score)
        return rescored[:limit]
