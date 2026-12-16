"""HTML loader."""

import logging
from collections.abc import Iterator

from bs4 import BeautifulSoup

from app.models import LoadedDocument
from app.services.loaders.blocks import Block, to_page
from app.services.loaders.text import is_text

logger = logging.getLogger(__name__)

_NOISE_TAGS = ("script", "style", "nav", "header", "footer", "noscript", "template")
_HEADING_TAGS = ("h1", "h2", "h3", "h4", "h5", "h6")
_BLOCK_TAGS = (
    "address", "article", "aside", "blockquote", "dd", "div", "dl", "dt", "figcaption", "figure",
    "li", "main", "ol", "p", "pre", "section", "table", "tr", "ul",
)
_HEADING_MARK = ""  # A private-use character, removed from the page before it is used.


class HtmlLoader:
    """Loads HTML pages, ignoring scripts, styles, navigation, headers and footers."""

    def accepts(self, data: bytes) -> bool:
        """Return whether the content is text."""
        return is_text(data)

    def load(self, data: bytes) -> LoadedDocument:
        """Extract the ``<title>`` and visible text as a single page. ``<h1>`` to ``<h6>`` become sections."""
        soup = BeautifulSoup(data, "html.parser")
        title = soup.title.get_text(" ", strip=True) if soup.title else None
        if soup.title:
            soup.title.decompose()
        for tag in soup(_NOISE_TAGS):
            tag.decompose()

        page = to_page(_html_blocks(soup), separator="\n")
        logger.debug("Loaded HTML with %d characters", len(page.text))
        return LoadedDocument(title=title or None, pages=[page])


def _html_blocks(soup: BeautifulSoup) -> Iterator[Block]:
    """Yield one block per visible line, keeping inline tags such as ``<sub>`` on their line."""
    for node in soup.find_all(string=lambda text: _HEADING_MARK in text):
        node.replace_with(node.replace(_HEADING_MARK, ""))
    for tag in soup("br"):
        tag.replace_with("\n")
    for tag in soup(("td", "th")):
        tag.append(" ")
    for tag in soup(_BLOCK_TAGS):
        tag.insert(0, "\n")
        tag.append("\n")
    for tag in soup(_HEADING_TAGS):
        tag.string = f"\n{_HEADING_MARK}{' '.join(tag.get_text().split())}\n"

    for line in soup.get_text().splitlines():
        text = " ".join(line.split())
        yield Block(text.removeprefix(_HEADING_MARK), is_heading=text.startswith(_HEADING_MARK))
