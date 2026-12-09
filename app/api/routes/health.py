from fastapi import APIRouter, Depends
from psycopg import Connection

from app.db.session import get_connection

router = APIRouter(tags=["health"])

@router.get("/health")
def health(conn: Connection = Depends(get_connection)) -> dict[str, str]:
    conn.execute("SELECT 1")
    return {"status": "ok", "database": "ok"}