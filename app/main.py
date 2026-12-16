"""FastAPI application entry point."""

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api.background import fail_interrupted_jobs
from app.api.errors import register_exception_handlers
from app.api.router import api_router
from app.core.config import settings
from app.core.logging import configure_logging
from app.db.session import open_pool, pool

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Open the database pool on startup and close it on shutdown."""
    logger.info("Starting up, llm_provider=%s, log_level=%s", settings.llm_provider, settings.log_level)
    open_pool()
    try:
        fail_interrupted_jobs()
        yield
    finally:
        pool.close()
        logger.info("Database pool closed, shutdown complete")

def create_app() -> FastAPI:
    """Configure logging, create the FastAPI application and mount all routes under ``/api/v1``."""
    configure_logging(settings.log_level)
    app = FastAPI(title="Research RAG Assistant", version="0.0.1", lifespan=lifespan)
    register_exception_handlers(app)
    app.include_router(api_router, prefix="/api/v1")
    logger.debug("Application created")
    return app

app = create_app()
