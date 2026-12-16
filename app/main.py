"""FastAPI application entry point."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.db.session import pool
from app.api.router import api_router

@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Open the database pool on startup and close it on shutdown."""
    pool.open(wait=True)
    yield
    pool.close()

def create_app() -> FastAPI:
    """Create the FastAPI application and mount all routes under ``/api/v1``."""
    app = FastAPI(title="Research RAG Assistant", version="0.0.1", lifespan=lifespan)
    app.include_router(api_router, prefix="/api/v1")
    return app

app = create_app()
