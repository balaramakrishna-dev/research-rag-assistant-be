from psycopg import Connection

from app.models.chunk import ChunkHit, NewChunk

class ChunkRepository:
    def __init__(self, conn: Connection) -> None:
        self._conn = conn

    def add_chunks(self, document_id: int, chunks: list[NewChunk]) -> None:
        with self._conn.cursor() as cur:
            cur.executemany(
                """
                INSERT INTO chunks
                    (document_id, chunk_index, page_number, content, embedding)
                VALUES (%s, %s, %s, %s, %s)
                """,
            [
                (document_id, c.chunk_index, c.page_number, c.content, c.embedding)
                for c in chunks
            ]
        )

    def vector_search(self, query_embedding: list[float], limit: int) -> list[ChunkHit]:
        rows = self._conn.execute(
            """
                SELECT id, document_id, page_number, content, 1 - (embedding <=> %s::vector) AS score
                FROM chunks
                ORDER BY embedding <=> %s::vector
                LIMIT %s
            """,
            (query_embedding, query_embedding, limit),
        ).fetchall()
        return [ChunkHit(*row) for row in rows]

    def keyword_search(self, query: str, limit: int) -> list[ChunkHit]:
        rows = self._conn.execute(
            """
                SELECT id, document_id, page_number, content, ts_rank_cd(content_tsv, q) AS score
                FROM chunks, websearch_to_tsquery('english', %s) AS q
                WHERE content_tsv @@ q
                ORDER BY score DESC
                LIMIT %s
            """,
            (query, limit),
        ).fetchall()
        return [ChunkHit(*row) for row in rows]