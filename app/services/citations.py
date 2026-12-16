"""Checks citations in generated text, whether it arrives whole or in pieces."""

import logging
import re
from collections.abc import Sequence

from app.models import Passage

logger = logging.getLogger(__name__)

_CITATION = re.compile(r"\s*\[(S\d+(?:\s*[,;]\s*S\d+)*)\]")
_MENTION = re.compile(r"\bS\d+\b")
_UNFINISHED = re.compile(r"\s*(?:\[[S\d,;\s]*)?$")


class CitationFilter:
    """Removes citations of unknown sources and records the valid ones.

    A streamed citation such as ``[S1]`` can arrive as ``[S`` and ``1]``, so text that
    might be the start of one is held back until the rest arrives. The output is the
    same however the text was divided.
    """

    def __init__(self, passages: Sequence[Passage]) -> None:
        """Set the passages that may be cited."""
        self._passages = {passage.source_id: passage for passage in passages}
        self._cited: set[str] = set()
        self._text = ""
        self._pending = ""

    @property
    def sources(self) -> list[Passage]:
        """Passages cited so far, most relevant first.

        If there are no proper citations, plain mentions such as "according to S2" are
        used, because small models do not always follow the citation format.
        """
        used = self._cited or set(_MENTION.findall(self._text))
        return [passage for source_id, passage in self._passages.items() if source_id in used]

    def feed(self, text: str) -> str:
        """Add generated text and return the part that is ready to show, which may be empty."""
        self._pending += text
        cut = _UNFINISHED.search(self._pending).start()
        ready, self._pending = self._pending[:cut], self._pending[cut:]
        return self._clean(ready)

    def finish(self) -> str:
        """Return any text still held back. Call once, after the last ``feed``."""
        ready, self._pending = self._pending.rstrip(), ""
        return self._clean(ready)

    def _clean(self, text: str) -> str:
        """Check the citations in finished text and drop whitespace before the first word."""
        cleaned = _CITATION.sub(self._check, text)
        if not self._text:
            cleaned = cleaned.lstrip()
        self._text += cleaned
        return cleaned

    def _check(self, match: re.Match[str]) -> str:
        """Return a citation with only its known sources, or nothing if it has none."""
        known = [source_id for source_id in re.findall(r"S\d+", match[1]) if source_id in self._passages]
        self._cited.update(known)
        if not known:
            logger.warning("Removed a citation of unknown sources: %s", match[1])
        return f" [{', '.join(known)}]" if known else ""
