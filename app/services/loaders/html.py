"""HTML loader."""

import logging

from bs4 import BeautifulSoup

from app.models import LoadedDocument, Page

logger = logging.getLogger(__name__)

_NOISE_TAGS = ("script", "style", "nav", "header", "footer", "noscript")

class HtmlLoader:
    """Loads HTML pages, ignoring scripts, styles, navigation, headers and footers."""

    def load(self, data: bytes) -> LoadedDocument:
        """Extract the ``<title>`` and remaining text as a single page."""
        soup = BeautifulSoup(data, "html.parser")
        for tag in soup(_NOISE_TAGS):
            tag.decompose()

        title = soup.title.get_text(strip=True) if soup.title else None
        text = soup.get_text(separator="\n", strip=True)
        logger.debug("Loaded HTML with %d characters", len(text))
        return LoadedDocument(title=title or None, pages=[Page(1, text)])
