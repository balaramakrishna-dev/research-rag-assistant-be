"""Application errors.

Services raise these without knowing about HTTP. ``app.api.errors`` turns them
into responses.
"""


class AppError(Exception):
    """Base class for every error the application raises on purpose."""


class NotFoundError(AppError):
    """Raised when something requested by ID does not exist. The message is safe to show to users."""


class DocumentError(AppError):
    """Raised when a file cannot be ingested. The message is safe to show to users."""


class UnsupportedFileTypeError(DocumentError):
    """Raised when no loader is registered for a file's extension."""


class InvalidDocumentError(DocumentError):
    """Raised when a file is corrupt, password-protected or otherwise unreadable."""


class EmptyDocumentError(DocumentError):
    """Raised when a file has no extractable text, such as a scanned PDF."""


class ServiceUnavailableError(AppError):
    """Raised when something the application depends on fails.

    The exception message is for logs only and may contain internal details. Users
    see ``public_message`` instead.
    """

    public_message = "A required service is unavailable. Try again later."


class EmbeddingError(ServiceUnavailableError):
    """Raised when text cannot be embedded."""

    public_message = "The embedding service is unavailable. Try again later."


class RerankerError(ServiceUnavailableError):
    """Raised when the reranker model cannot be loaded or used."""

    public_message = "The reranker is unavailable. Try again later."


class LanguageModelError(ServiceUnavailableError):
    """Raised when the language model fails or returns no text."""

    public_message = "The language model is unavailable. Try again later."


class LanguageModelLimitError(LanguageModelError):
    """Raised when the language model provider's usage limit is reached."""

    public_message = "The language model's usage limit has been reached. Try again later."
