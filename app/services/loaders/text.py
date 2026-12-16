"""Plain text and Markdown loaders."""

import codecs
import logging
import re
from collections.abc import Iterator

from app.models import LoadedDocument, Page
from app.services.loaders.blocks import Block, to_page

logger = logging.getLogger(__name__)

_UTF16_BOMS = (codecs.BOM_UTF16_LE, codecs.BOM_UTF16_BE)
_MARKDOWN_HEADING = re.compile(r"^ {0,3}#{1,6}\s+(.+?)(?:\s+#+)?\s*$")
_CODE_FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})")


def is_text(data: bytes) -> bool:
    """Return whether the data looks like text. Binary files nearly always contain NUL bytes."""
    return data.startswith(_UTF16_BOMS) or b"\x00" not in data


def decode_text(data: bytes) -> str:
    """Decode UTF-16 or UTF-8 text, or Windows-1252 if it is neither."""
    if data.startswith(_UTF16_BOMS):
        return data.decode("utf-16", errors="replace")
    try:
        return data.decode("utf-8-sig")
    except UnicodeDecodeError:
        return data.decode("cp1252", errors="replace")


class TextLoader:
    """Loads ``.txt`` files as they are."""

    def accepts(self, data: bytes) -> bool:
        """Return whether the content is text."""
        return is_text(data)

    def load(self, data: bytes) -> LoadedDocument:
        """Return the text as a single page."""
        text = decode_text(data)
        logger.debug("Loaded text with %d characters", len(text))
        return LoadedDocument(title=None, pages=[Page(1, text)])


class MarkdownLoader:
    """Loads ``.md`` files, using ``#`` headings as sections. Other syntax is kept."""

    def accepts(self, data: bytes) -> bool:
        """Return whether the content is text."""
        return is_text(data)

    def load(self, data: bytes) -> LoadedDocument:
        """Return the text as a single page. The first heading becomes the title."""
        blocks = list(_markdown_blocks(decode_text(data)))
        title = next((block.text for block in blocks if block.is_heading), None)
        logger.debug("Loaded Markdown with %d blocks", len(blocks))
        return LoadedDocument(title=title, pages=[to_page(blocks)])


def _markdown_blocks(text: str) -> Iterator[Block]:
    """Yield headings and the text between them, ignoring ``#`` lines inside code."""
    body: list[str] = []
    fence: str | None = None
    for line in text.splitlines():
        if marker := _CODE_FENCE.match(line):
            if fence is None:
                fence = marker[1]
            elif marker[1].startswith(fence):
                fence = None
        heading = _MARKDOWN_HEADING.match(line) if fence is None else None
        if heading:
            yield Block("\n".join(body))
            yield Block(heading[1], is_heading=True)
            body = []
        else:
            body.append(line)
    yield Block("\n".join(body))
