"""Aggregates every route module into a single API router."""

from fastapi import APIRouter

from app.api.routes import documents, health, search

api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(search.router)
api_router.include_router(documents.router)
