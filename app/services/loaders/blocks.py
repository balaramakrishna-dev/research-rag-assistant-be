"""Builds pages from text whose headings are already known."""

from collections.abc import Iterable
from dataclasses import dataclass

from app.models import Page


@dataclass(frozen=True, slots=True)
class Block:
    """A heading, or a paragraph or other body text."""

    text: str
    is_heading: bool = False


def to_page(blocks: Iterable[Block], separator: str = "\n\n") -> Page:
    """Join blocks into page 1, recording which lines are headings.

    If there are no headings, ``heading_lines`` is None, so that headings are looked
    for by pattern instead.
    """
    texts: list[str] = []
    heading_lines: set[int] = set()
    line_number = 0
    for block in blocks:
        text = " ".join(block.text.split()) if block.is_heading else block.text.strip()
        if not text:
            continue
        if block.is_heading:
            heading_lines.add(line_number)
        texts.append(text)
        line_number += len(text.splitlines()) + separator.count("\n") - 1
    return Page(1, separator.join(texts), frozenset(heading_lines) or None)
