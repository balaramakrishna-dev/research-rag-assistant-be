"""Data access for the ``chunks`` table."""

import logging
from collections.abc import Callable
from contextlib import AbstractContextManager

from psycopg import Connection

from app.models import ChunkHit, ContextChunk, NewChunk, SearchFilters

logger = logging.getLogger(__name__)


class ChunkRepository:
    """Stores document chunks and searches them by vector or keyword."""

    def __init__(self, conn: Connection) -> None:
        """Bind the repository to a connection. The caller owns the transaction."""
        self._conn = conn

    def add_chunks(self, document_id: int, chunks: list[NewChunk]) -> None:
        """Insert all chunks of a document.

        Args:
            document_id: ID of the stored document that owns the chunks.
            chunks: Embedded chunks to insert.
        """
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
        logger.debug("Inserted %d chunks for document id=%d", len(chunks), document_id)

    def vector_search(self, query_embedding: list[float], limit: int, filters: SearchFilters | None = None) -> list[ChunkHit]:
        """Find the chunks closest in meaning to a query embedding.

        Args:
            query_embedding: Embedding of the search query.
            limit: Maximum number of hits.
            filters: Optional restrictions on which documents to search.

        Returns:
            Hits scored by cosine similarity, best first.
        """
        rows = self._conn.execute(
            """
                SELECT id, document_id, page_number, section, content, 1 - (embedding <=> %s::vector) AS score
                FROM chunks
                WHERE (%s::int[] IS NULL OR document_id = ANY(%s::int[]))
                ORDER BY embedding <=> %s::vector
                LIMIT %s
            """,
            (query_embedding, *self._document_ids_params(filters), query_embedding, limit),
        ).fetchall()
        logger.debug("Vector search returned %d hits", len(rows))
        return [ChunkHit(*row) for row in rows]

    def keyword_search(self, query: str, limit: int, filters: SearchFilters | None = None) -> list[ChunkHit]:
        """Find chunks that share words with the query, using BM25.

        The query is matched as plain text (``|||``) rather than parsed as query
        syntax (``@@@``), so punctuation in user input cannot cause an error.

        Args:
            query: Raw search text from the user.
            limit: Maximum number of hits.
            filters: Optional restrictions on which documents to search.

        Returns:
            Hits scored by BM25, best first.
        """
        rows = self._conn.execute(
            """
                SELECT id, document_id, page_number, section, content, paradedb.score(id) AS score
                FROM chunks
                WHERE content ||| %s
                  AND (%s::int[] IS NULL OR document_id = ANY(%s::int[]))
                ORDER BY score DESC
                LIMIT %s
            """,
            (query, *self._document_ids_params(filters), limit),
        ).fetchall()
        logger.debug("Keyword search returned %d hits", len(rows))
        return [ChunkHit(*row) for row in rows]

    def get_with_neighbors(self, chunk_ids: list[int], window: int) -> list[ContextChunk]:
        """Return chunks plus those just before and after them in the same section.

        Args:
            chunk_ids: IDs of the chunks to expand.
            window: How many neighbours to include on each side.

        Returns:
            Distinct chunks ordered by document and chunk index.
        """
        rows = self._conn.execute(
            """
                SELECT DISTINCT c.id, c.document_id, d.file_name, c.chunk_index, c.page_number, c.section, c.content
                FROM chunks AS hit
                JOIN chunks AS c
                  ON c.document_id = hit.document_id
                 AND c.section IS NOT DISTINCT FROM hit.section
                 AND c.chunk_index BETWEEN hit.chunk_index - %s AND hit.chunk_index + %s
                JOIN documents AS d ON d.id = c.document_id
                WHERE hit.id = ANY(%s)
                ORDER BY c.document_id, c.chunk_index
            """,
            (window, window, chunk_ids),
        ).fetchall()
        logger.debug("Expanded %d hits to %d chunks", len(chunk_ids), len(rows))
        return [ContextChunk(*row) for row in rows]

    def list_sections(self) -> set[tuple[int, str | None]]:
        """Return every distinct (document ID, section) pair that has chunks."""
        sections = set(self._conn.execute("SELECT DISTINCT document_id, section FROM chunks").fetchall())
        logger.debug("Listed %d sections", len(sections))
        return sections

    @staticmethod
    def _document_ids_params(filters: SearchFilters | None,) -> tuple[list[int] | None, list[int] | None]:
        """Return the document filter twice, once for each SQL placeholder.

        Both values are None when there is no filter, which disables it in the query.
        """
        ids = list(filters.document_ids) if filters and filters.document_ids else None
        return ids, ids


# Opens a repository whose database connection is held only inside the ``with`` block.
ChunkRepositoryFactory = Callable[[], AbstractContextManager[ChunkRepository]]
