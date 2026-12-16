"""Plain text and Markdown loader."""

import logging

from app.models import LoadedDocument, Page

logger = logging.getLogger(__name__)


class TextLoader:
    """Loads ``.txt`` and ``.md`` files as they are. Markdown syntax is kept."""

    def load(self, data: bytes) -> LoadedDocument:
        """Decode the file as UTF-8, replacing invalid bytes, and return it as a single page."""
        text = data.decode("utf-8", errors="replace")
        logger.debug("Loaded text with %d characters", len(text))
        return LoadedDocument(title=None, pages=[Page(1, text)])
