import re

from app.models.chunk import TextPiece
from app.models.document import Page
from app.services.interfaces import TextSplitter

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


class SectionSplitter:
    def __init__(self, splitter: TextSplitter) -> None:
        self._splitter = splitter

    def split(self, pages: list[Page]) -> list[TextPiece]:
        pieces: list[TextPiece] = []
        section: str | None = None

        for page in pages:
            buffer: list[str] = []
            for line in _join_split_headings(page.text.splitlines()):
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