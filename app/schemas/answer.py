"""API schemas for answers."""

from typing import Annotated

from pydantic import BaseModel, Field


class AnswerRequest(BaseModel):
    """A question with an optional document filter."""

    question: str = Field(min_length=1, max_length=1000)
    document_ids: list[Annotated[int, Field(ge=1)]] | None = Field(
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
