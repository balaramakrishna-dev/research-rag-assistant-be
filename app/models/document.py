"""Domain models for documents."""

from dataclasses import dataclass

@dataclass(frozen=True, slots=True)
class NewDocument:
    """A document ready to be stored. ``content_hash`` is the SHA-256 of the file."""

    title: str
    file_name: str
    content_hash: str


@dataclass(frozen=True, slots=True)
class Page:
    """The text of one page. ``page_number`` starts at 1.

    ``heading_lines`` holds the zero-based numbers of the lines that are headings, for
    file types that mark them. None means unknown, so they must be found by pattern.
    """

    page_number: int
    text: str
    heading_lines: frozenset[int] | None = None


@dataclass(frozen=True, slots=True)
class LoadedDocument:
    """Text extracted from a file by a loader.

    ``title`` is None when the file's metadata has no title.
    """

    title: str | None
    pages: list[Page]
