from psycopg import Connection

from app.models.chunk import ChunkHit, NewChunk, SearchFilters


class ChunkRepository:
    def __init__(self, conn: Connection) -> None:
        self._conn = conn

    def add_chunks(self, document_id: int, chunks: list[NewChunk]) -> None:
        with self._conn.cursor() as cur:
            cur.executemany(
                """
                INSERT INTO chunks
                    (document_id, chunk_index, page_number, section, content, embedding, embedding_model)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
                """,
                [
                    (document_id, c.chunk_index, c.page_number, c.section,
                     c.content, c.embedding, c.embedding_model)
                    for c in chunks
                ],
            )

    def vector_search(self, query_embedding: list[float], limit: int, filters: SearchFilters | None = None) -> list[ChunkHit]:
        rows = self._conn.execute(
            """
                SELECT id, document_id, page_number, content, 1 - (embedding <=> %s::vector) AS score
                FROM chunks
                WHERE (%s::int[] IS NULL OR document_id = ANY(%s::int[]))
                ORDER BY embedding <=> %s::vector
                LIMIT %s
            """,
            (query_embedding, *self._document_ids_params(filters), query_embedding, limit),
        ).fetchall()
        return [ChunkHit(*row) for row in rows]

    def keyword_search(self, query: str, limit: int, filters: SearchFilters | None = None) -> list[ChunkHit]:
        rows = self._conn.execute(
            """
                SELECT id, document_id, page_number, content, paradedb.score(id) AS score
                FROM chunks
                WHERE content ||| %s
                  AND (%s::int[] IS NULL OR document_id = ANY(%s::int[]))
                ORDER BY score DESC
                LIMIT %s
            """,
            (query, *self._document_ids_params(filters), limit),
        ).fetchall()
        return [ChunkHit(*row) for row in rows]

    @staticmethod
    def _document_ids_params(filters: SearchFilters | None,) -> tuple[list[int] | None, list[int] | None]:
        ids = list(filters.document_ids) if filters and filters.document_ids else None
        return ids, ids