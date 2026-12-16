"""PostgreSQL connection pool and the per-request connection dependency."""

import logging
from collections.abc import Iterator

from pgvector.psycopg import register_vector
from psycopg import Connection
from psycopg_pool import ConnectionPool, PoolTimeout

from app.core.config import settings

logger = logging.getLogger(__name__)


def _configure(conn: Connection) -> None:
    """Register pgvector types on each new pooled connection."""
    register_vector(conn)
    logger.debug("New database connection configured")

pool = ConnectionPool(
    conninfo=settings.database_url,
    min_size=1,
    max_size=10,
    configure=_configure,
    check=ConnectionPool.check_connection,  # Replace connections lost while idle.
    timeout=10,
    open=False,
)

def open_pool() -> None:
    """Open the pool and wait for a first connection.

    Raises:
        PoolTimeout: If the database cannot be reached.
    """
    try:
        pool.open(wait=True, timeout=10)
    except PoolTimeout:
        logger.critical("Cannot connect to the database. Check that it is running and that DATABASE_URL is correct")
        pool.close()
        raise
    logger.info("Database pool opened, max_size=%d", pool.max_size)


def get_connection() -> Iterator[Connection]:
    """Yield a pooled connection for the duration of one request.

    The transaction commits when the request succeeds and rolls back if it raises.
    """
    with pool.connection() as conn:
        logger.debug("Database connection acquired")
        yield conn
    logger.debug("Database connection released")
