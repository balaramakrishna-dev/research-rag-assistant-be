from dataclasses import replace

from sentence_transformers import CrossEncoder

from app.models.chunk import ChunkHit


class CrossEncoderReranker:
    def __init__(self, model: str) -> None:
        self._model = CrossEncoder(model)

    def rerank(self, query: str, hits: list[ChunkHit], limit: int) -> list[ChunkHit]:
        if not hits:
            return []
        scores = self._model.predict([(query, hit.content) for hit in hits])
        rescored = [replace(hit, score=float(s)) for hit, s in zip(hits, scores)]
        rescored.sort(key=lambda h: h.score, reverse=True)
        return rescored[:limit]