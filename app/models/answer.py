"""Domain models for answer generation."""

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class ContextChunk:
    """A stored chunk with the details needed to merge and cite it."""

    chunk_id: int
    document_id: int
    file_name: str
    chunk_index: int
    page_number: int
    section: str | None
    content: str


@dataclass(frozen=True, slots=True)
class Passage:
    """Continuous text from one section, built from neighbouring chunks.

    ``source_id`` (such as ``S1``) is how the LLM refers to the passage.
    """

    source_id: str
    document_id: int
    file_name: str
    section: str | None
    pages: tuple[int, ...]
    content: str


@dataclass(frozen=True, slots=True)
class Answer:
    """A generated answer and the passages it cites.

    ``answered`` is False when the documents do not contain an answer.
    """

    text: str
    answered: bool
    sources: list[Passage]


@dataclass(frozen=True, slots=True)
class AnswerDelta:
    """The next piece of an answer that is still being written."""

    text: str
