"""API schemas for answers."""

from pydantic import BaseModel, Field

from app.schemas.common import DocumentId, QueryText


class AnswerRequest(BaseModel):
    """A question with an optional document filter."""

    question: QueryText
    document_ids: list[DocumentId] | None = Field(
        default=None,
        examples=[None],
        description="Optional. Omit, null or [] to use all documents.",
    )


class AnswerSource(BaseModel):
    """A passage cited in the answer."""

    source_id: str = Field(description="Matches the citations in the answer, such as S1.")
    document_id: int
    file_name: str
    section: str | None = Field(
        description="Heading the passage appears under, or null if it comes before the first heading.",
    )
    pages: list[int]
    content: str


class AnswerResponse(BaseModel):
    """The generated answer and its sources."""

    question: str
    answer: str
    answered: bool = Field(description="False when the documents do not contain an answer.")
    sources: list[AnswerSource]


class AnswerStreamDelta(BaseModel):
    """Data of a ``delta`` event: the next piece of the answer."""

    text: str


class AnswerStreamError(BaseModel):
    """Data of an ``error`` event: why the answer could not be finished."""

    detail: str
