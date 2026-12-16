"""Turns exceptions into HTTP responses.

Every error response has a ``detail`` field, as FastAPI's own errors do. Internal
details are logged but never sent to the client.
"""

import logging

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from psycopg import OperationalError

from app.core.exceptions import DocumentError, NotFoundError, ServiceUnavailableError

logger = logging.getLogger(__name__)


def register_exception_handlers(app: FastAPI) -> None:
    """Attach every exception handler to the application."""
    app.add_exception_handler(RequestValidationError, _handle_validation_error)
    app.add_exception_handler(NotFoundError, _handle_not_found)
    app.add_exception_handler(DocumentError, _handle_document_error)
    app.add_exception_handler(ServiceUnavailableError, _handle_service_unavailable)
    app.add_exception_handler(OperationalError, _handle_database_unavailable)
    app.add_exception_handler(Exception, _handle_unexpected_error)


def _error(status_code: int, detail: object) -> JSONResponse:
    """Build an error response."""
    return JSONResponse({"detail": detail}, status_code=status_code)


def _handle_validation_error(request: Request, exc: RequestValidationError) -> JSONResponse:
    """Return 422 with the reason for each invalid field.

    Unlike FastAPI's default, the rejected input is not echoed back, because some
    invalid text cannot be encoded in a response.
    """
    errors = [{"type": e["type"], "loc": e["loc"], "msg": e["msg"]} for e in exc.errors()]
    logger.warning("Invalid request, path=%s, errors=%s", request.url.path, errors)
    return _error(status.HTTP_422_UNPROCESSABLE_CONTENT, errors)


def _handle_not_found(request: Request, exc: NotFoundError) -> JSONResponse:
    """Return 404 when a requested item does not exist."""
    logger.warning("Not found, path=%s: %s", request.url.path, exc)
    return _error(status.HTTP_404_NOT_FOUND, str(exc))


def _handle_document_error(request: Request, exc: DocumentError) -> JSONResponse:
    """Return 422 with the reason a document was rejected."""
    logger.warning("Document rejected, path=%s: %s", request.url.path, exc)
    return _error(status.HTTP_422_UNPROCESSABLE_CONTENT, str(exc))


def _handle_service_unavailable(request: Request, exc: ServiceUnavailableError) -> JSONResponse:
    """Return 503 when the embedder, reranker or language model fails."""
    logger.error("%s, path=%s: %s", type(exc).__name__, request.url.path, exc)
    return _error(status.HTTP_503_SERVICE_UNAVAILABLE, exc.public_message)


def _handle_database_unavailable(request: Request, exc: OperationalError) -> JSONResponse:
    """Return 503 when the database is down or every pooled connection is busy."""
    logger.error("Database unavailable, path=%s: %s: %s", request.url.path, type(exc).__name__, exc)
    return _error(status.HTTP_503_SERVICE_UNAVAILABLE, "The database is unavailable. Try again later.")


def _handle_unexpected_error(request: Request, exc: Exception) -> JSONResponse:
    """Return 500 for a bug. Uvicorn logs the traceback, so only the request is logged here."""
    logger.error("Unexpected %s, request=%s %s", type(exc).__name__, request.method, request.url.path)
    return _error(status.HTTP_500_INTERNAL_SERVER_ERROR, "Internal server error")
