"""Health check endpoint."""

import logging

from fastapi import APIRouter, Depends
from psycopg import Connection

from app.db.session import get_connection

logger = logging.getLogger(__name__)

router = APIRouter(tags=["health"])

@router.get("/health")
def health(conn: Connection = Depends(get_connection)) -> dict[str, str]:
    """Report that the API is running and can reach the database."""
    conn.execute("SELECT 1")
    logger.debug("Health check passed")
    return {"status": "ok", "database": "ok"}
