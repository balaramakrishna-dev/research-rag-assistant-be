import re

from app.models.chunk import TextPiece
from app.models.document import Page
from app.services.interfaces import TextSplitter

_NAMED = r"abstract|introduction|related work|background|methods?|methodology|experiments?|results|discussion|conclusions?|references|acknowledg(e)?ments?|appendix"
_HEADING = re.compile(
    rf"""^(
        (\d+(\.\d+)*\.?|[IVX]+\.)\s+[A-Z][^\n]{{2,80}}   # 1 Intro / 2.1 Setup / III. RESULTS
        | ({_NAMED})\s*:?                                # Abstract, References
    )$""",
    re.IGNORECASE | re.VERBOSE,
)


class SectionSplitter:
    def __init__(self, splitter: TextSplitter) -> None:
        self._splitter = splitter

    def split(self, pages: list[Page]) -> list[TextPiece]:
        pieces: list[TextPiece] = []
        section: str | None = None

        for page in pages:
            buffer: list[str] = []
            for line in page.text.splitlines():
                stripped = line.strip()
                if _HEADING.match(stripped):
                    pieces += self._flush(page.page_number, section, buffer)
                    section, buffer = stripped.rstrip(":"), []
                else:
                    buffer.append(line)
            pieces += self._flush(page.page_number, section, buffer)

        return pieces

    def _flush(self, page_number: int, section: str | None, lines: list[str]) -> list[TextPiece]:
        text = "\n".join(lines).strip()
        if not text:
            return []
        return [TextPiece(page_number, section, chunk) for chunk in self._splitter.split_text(text)]