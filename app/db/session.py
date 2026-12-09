from collections.abc import Iterator

from pgvector.psycopg import register_vector
from psycopg import Connection
from psycopg_pool import ConnectionPool

from app.core.config import settings

def _configure(conn: Connection) -> None:
    register_vector(conn)

pool = ConnectionPool(
    conninfo=settings.database_url,
    min_size=1,
    max_size=10,
    configure=_configure,
    open=False,
)

def get_connection() -> Iterator[Connection]:
    with pool.connection() as conn:
        yield conn