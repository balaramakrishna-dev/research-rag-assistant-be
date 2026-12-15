from dataclasses import dataclass

@dataclass(frozen=True, slots=True)
class NewDocument:
    title: str
    file_name: str
    content_hash: str


@dataclass(frozen=True, slots=True)
class Page:
    page_number: int
    text: str


@dataclass(frozen=True, slots=True)
class LoadedDocument:
    title: str | None
    pages: list[Page]