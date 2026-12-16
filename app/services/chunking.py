"""Section-aware text chunking."""

import logging
import re

from app.models import Page, TextPiece
from app.services.interfaces import TextSplitter

logger = logging.getLogger(__name__)

_NAMED = r"abstract|introduction|related work|background|methods?|methodology|experiments?|results|discussion|conclusions?|references|acknowledg(e)?ments?|appendix"
# Case-sensitive on purpose: "1 cm spacing" and "18 MeV, the..." are prose, not headings.
_HEADING = re.compile(
    rf"""^(?:
        \d{{1,2}}(?:\.\d{{1,2}})*\.?\s+(?=(?:An?\s|[A-Z][a-z]{{2}}|[A-Z]{{2}}))[^\n]{{3,100}}(?<![.,;])  # 1 Intro / 2.1 Setup
        | [IVX]+\.\s+(?:[A-Z][A-Z\s&,:-]{{3,80}}|(?i:{_NAMED}))                                  # III. RESULTS
        | (?=[A-Z])(?i:{_NAMED})\s*:?                                                          # Abstract, References
    )$""",
    re.VERBOSE,
)
_LONE_NUMBER = re.compile(r"^\d{1,2}(?:\.\d{1,2})*\.$")


def _join_split_headings(lines: list[str]) -> list[str]:
    """Rejoin headings whose number and title are on separate lines.

    Some PDFs extract "4. Summary" as "4." followed by "Summary".
    """
    joined: list[str] = []
    for line in lines:
        if joined and _LONE_NUMBER.match(joined[-1].strip()):
            candidate = f"{joined[-1].strip()} {line.strip()}"
            if _HEADING.match(candidate):
                joined[-1] = candidate
                continue
        joined.append(line)
    return joined


def _label_lines(page: Page) -> list[tuple[str, bool]]:
    """Return each line of a page with whether it is a heading."""
    lines = page.text.splitlines()
    if page.heading_lines is not None:
        return [(line, number in page.heading_lines) for number, line in enumerate(lines)]
    return [(line, bool(_HEADING.match(line.strip()))) for line in _join_split_headings(lines)]


class SectionSplitter:
    """Splits pages into chunks labelled with their section heading.

    Chunks never cross a page or section boundary. File types such as PDF do not mark
    their headings, so those are found by pattern and unusual ones can be missed.
    """

    def __init__(self, splitter: TextSplitter) -> None:
        """Wrap a text splitter.

        Args:
            splitter: Splits the text of each section into chunks.
        """
        self._splitter = splitter

    def split(self, pages: list[Page]) -> list[TextPiece]:
        """Split pages into chunks, carrying each section over to the next page.

        The heading itself is stored as the section label, not in the chunk text.

        Args:
            pages: Document pages in reading order.

        Returns:
            Text pieces in reading order. Empty if the pages contain no body text.
        """
        pieces: list[TextPiece] = []
        section: str | None = None

        for page in pages:
            buffer: list[str] = []
            for line, is_heading in _label_lines(page):
                if is_heading:
                    pieces += self._flush(page.page_number, section, buffer)
                    section, buffer = line.strip().rstrip(":"), []
                else:
                    buffer.append(line)
            pieces += self._flush(page.page_number, section, buffer)

        sections = {piece.section for piece in pieces if piece.section}
        logger.info("Split %d pages into %d chunks across %d sections", len(pages), len(pieces), len(sections))
        return pieces

    def _flush(self, page_number: int, section: str | None, lines: list[str]) -> list[TextPiece]:
        """Split the lines collected for one section, or return [] if they are blank."""
        text = "\n".join(lines).strip()
        if not text:
            return []
        return [TextPiece(page_number, section, chunk) for chunk in self._splitter.split_text(text)]
