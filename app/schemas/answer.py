"""API schemas for answers."""

from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.common import DocumentId, QueryText


class AnswerRequest(BaseModel):
    """A question with an optional document filter and conversation."""

    question: QueryText
    document_ids: list[DocumentId] | None = Field(
        default=None,
        examples=[None],
        description="Optional. Omit, null or [] to use all documents.",
    )
    conversation_id: UUID | None = Field(
        default=None,
        examples=[None],
        description="Send the ID from an earlier answer to ask a follow-up. Omit to start a new conversation.",
    )


class SourceLocation(BaseModel):
    """Where a cited passage came from."""

    model_config = ConfigDict(from_attributes=True)

    source_id: str = Field(description="Matches the citations in the answer, such as S1.")
    document_id: int
    file_name: str
    section: str | None = Field(
        description="Heading the passage appears under, or null if it comes before the first heading.",
    )
    pages: list[int] = Field(description="Always [1] for files without pages, such as Word and HTML.")


class AnswerSource(SourceLocation):
    """A passage cited in the answer."""

    content: str


class AnswerWarning(BaseModel):
    """A cited sentence that may not match its sources."""

    sentence: str
    source_ids: list[str] = Field(description="The sources the sentence cites.")
    missing: list[str] = Field(description="Numbers and names in the sentence that those sources do not contain.")


class AnswerResponse(BaseModel):
    """The generated answer and its sources."""

    question: str
    answer: str
    answered: bool = Field(description="False when the documents do not contain an answer.")
    sources: list[AnswerSource]
    warnings: list[AnswerWarning] = Field(
        description="Cited sentences to double-check. An empty list does not prove that the answer is correct.",
    )
    conversation_id: UUID | None = Field(
        description="Send it with the next question to ask a follow-up. Null if the answer could not be saved.",
    )


class AnswerStreamDelta(BaseModel):
    """Data of a ``delta`` event: the next piece of the answer."""

    text: str


class AnswerStreamError(BaseModel):
    """Data of an ``error`` event: why the answer could not be finished."""

    detail: str
