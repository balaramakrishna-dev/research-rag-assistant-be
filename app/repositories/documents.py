"""Data access for the ``documents`` table."""

from psycopg import Connection

from app.models import NewDocument


class DocumentRepository:
    """Stores, finds and deletes documents."""

    def __init__(self, conn: Connection) -> None:
        """Bind the repository to a connection. The caller owns the transaction."""
        self._conn = conn

    def find_id_by_hash(self, content_hash: str) -> int | None:
        """Return the ID of the document with this content hash, or None."""
        row = self._conn.execute(
            "SELECT id FROM documents WHERE content_hash = %s",
            (content_hash,),
        ).fetchone()
        return row[0] if row else None

    def add(self, document: NewDocument) -> int:
        """Insert a document and return its new ID."""
        row = self._conn.execute(
            """
            INSERT INTO documents (title, file_name, content_hash)
            VALUES (%s, %s, %s)
            RETURNING id
            """,
            (document.title, document.file_name, document.content_hash),
        ).fetchone()
        return row[0]

    def delete_by_file_name(self, file_name: str) -> None:
        """Delete the document with this file name, if any, along with its chunks."""
        self._conn.execute("DELETE FROM documents WHERE file_name = %s", (file_name,))

    def list_file_names(self) -> dict[int, str]:
        """Return the file name of every document, keyed by document ID."""
        return dict(self._conn.execute("SELECT id, file_name FROM documents").fetchall())
