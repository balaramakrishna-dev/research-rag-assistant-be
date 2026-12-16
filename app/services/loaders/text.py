"""Plain text and Markdown loader."""

from app.models import LoadedDocument, Page

class TextLoader:
    """Loads ``.txt`` and ``.md`` files as they are. Markdown syntax is kept."""

    def load(self, data: bytes) -> LoadedDocument:
        """Decode the file as UTF-8, replacing invalid bytes, and return it as a single page."""
        text = data.decode("utf-8", errors="replace")
        return LoadedDocument(title=None, pages=[Page(1, text)])
