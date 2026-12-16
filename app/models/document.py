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
    """The text of one page. ``page_number`` starts at 1."""

    page_number: int
    text: str


@dataclass(frozen=True, slots=True)
class LoadedDocument:
    """Text extracted from a file by a loader.

    ``title`` is None when the file's metadata has no title.
    """

    title: str | None
    pages: list[Page]
