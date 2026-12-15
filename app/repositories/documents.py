from psycopg import Connection

from app.models.document import NewDocument


class DocumentRepository:
    def __init__(self, conn: Connection) -> None:
        self._conn = conn

    def find_id_by_hash(self, content_hash: str) -> int | None:
        row = self._conn.execute(
            "SELECT id FROM documents WHERE content_hash = %s",
            (content_hash,),
        ).fetchone()
        return row[0] if row else None

    def add(self, document: NewDocument) -> int:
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
        self._conn.execute("DELETE FROM documents WHERE file_name = %s", (file_name,))