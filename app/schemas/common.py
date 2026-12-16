"""Field types shared by request schemas."""

from typing import Annotated

from pydantic import AfterValidator, Field, StringConstraints

_MAX_POSTGRES_INT = 2_147_483_647


def _reject_null_characters(value: str) -> str:
    """Reject NUL characters, which PostgreSQL cannot store or search for."""
    if "\x00" in value:
        raise ValueError("must not contain null characters")
    return value


QueryText = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=1000),
    AfterValidator(_reject_null_characters),
]
DocumentId = Annotated[int, Field(ge=1, le=_MAX_POSTGRES_INT)]
