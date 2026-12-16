"""Reranking with a cross-encoder model."""

from dataclasses import replace

from app.models import ChunkHit


class CrossEncoderReranker:
    """Reranks hits by scoring each query and chunk together.

    This is more accurate than comparing separate embeddings but slower, so it runs
    only on a short list of candidates.
    """

    def __init__(self, model: str) -> None:
        """Load the model, downloading it on first use.

        Args:
            model: Hugging Face name of the cross-encoder.
        """
        # Imported here because it loads PyTorch, which takes several seconds.
        from sentence_transformers import CrossEncoder

        self._model = CrossEncoder(model)

    def rerank(self, query: str, hits: list[ChunkHit], limit: int) -> list[ChunkHit]:
        """Score hits against the query and keep the best ones.

        Args:
            query: The user's search query.
            hits: Candidate chunks, in any order.
            limit: Maximum number of hits to return.

        Returns:
            Hits with their scores replaced by the model's, best first.
        """
        if not hits:
            return []
        scores = self._model.predict([(query, hit.content) for hit in hits])
        rescored = [replace(hit, score=float(s)) for hit, s in zip(hits, scores)]
        rescored.sort(key=lambda h: h.score, reverse=True)
        return rescored[:limit]
