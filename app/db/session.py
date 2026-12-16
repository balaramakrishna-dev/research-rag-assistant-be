"""PostgreSQL connection pool and the per-request connection dependency."""

from collections.abc import Iterator

from pgvector.psycopg import register_vector
from psycopg import Connection
from psycopg_pool import ConnectionPool

from app.core.config import settings

def _configure(conn: Connection) -> None:
    """Register pgvector types on each new pooled connection."""
    register_vector(conn)

pool = ConnectionPool(
    conninfo=settings.database_url,
    min_size=1,
    max_size=10,
    configure=_configure,
    open=False,
)

def get_connection() -> Iterator[Connection]:
    """Yield a pooled connection for the duration of one request.

    The transaction commits when the request succeeds and rolls back if it raises.
    """
    with pool.connection() as conn:
        yield conn
