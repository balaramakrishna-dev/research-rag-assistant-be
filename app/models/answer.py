"""Domain models for answer generation."""

from dataclasses import dataclass, field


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
class CitationWarning:
    """A cited sentence that may not match its sources.

    ``missing`` lists the numbers and names that the cited sources do not contain.
    """

    sentence: str
    source_ids: list[str]
    missing: list[str]


@dataclass(frozen=True, slots=True)
class Answer:
    """A generated answer and the passages it cites.

    ``answered`` is False when the documents do not contain an answer. ``warnings``
    lists cited sentences that may not match their sources.
    """

    text: str
    answered: bool
    sources: list[Passage]
    warnings: list[CitationWarning] = field(default_factory=list)


@dataclass(frozen=True, slots=True)
class AnswerDelta:
    """The next piece of an answer that is still being written."""

    text: str
