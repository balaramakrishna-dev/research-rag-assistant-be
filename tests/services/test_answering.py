"""Tests for how language model replies become answers. No database or model is needed."""

from collections.abc import AsyncIterator, Iterator
from contextlib import contextmanager

import pytest

from app.models import Answer, AnswerDelta, ChunkHit, ContextChunk, SearchResult
from app.services.answering import NOT_FOUND_TEXT, AnswerService

pytestmark = pytest.mark.anyio

QUESTION = "What is the beam energy?"
CONTENT = "The beam energy is 18 MeV."


class FakeSearch:
    """Finds one chunk, or nothing."""

    def __init__(self, found: bool) -> None:
        self._hits = [ChunkHit(1, 1, 2, "Results", CONTENT, 1.0)] if found else []

    def search(self, query: str, **options: object) -> SearchResult:
        return SearchResult(self._hits)


class FakeChunks:
    """Returns the context of the chunk that ``FakeSearch`` finds."""

    def get_with_neighbors(self, chunk_ids: list[int], window: int) -> list[ContextChunk]:
        return [ContextChunk(i, 1, "paper.pdf", 0, 2, "Results", CONTENT) for i in chunk_ids]


@contextmanager
def open_fake_chunks() -> Iterator[FakeChunks]:
    yield FakeChunks()


class FakeLanguageModel:
    """Gives a fixed reply, streamed in pieces of ``piece_size`` characters."""

    def __init__(self, reply: str, piece_size: int) -> None:
        self._reply = reply
        self._piece_size = piece_size
        self.called = False

    async def generate(self, instructions: str, prompt: str) -> str:
        self.called = True
        return self._reply

    async def stream(self, instructions: str, prompt: str) -> AsyncIterator[str]:
        self.called = True
        for start in range(0, len(self._reply), self._piece_size):
            yield self._reply[start : start + self._piece_size]


def make_service(llm: FakeLanguageModel, found: bool = True) -> AnswerService:
    return AnswerService(FakeSearch(found), open_fake_chunks, llm)


async def stream(service: AnswerService) -> tuple[str, Answer]:
    """Return the streamed text and the final answer."""
    passages = await service.find_passages(QUESTION)
    items = [item async for item in service.stream(QUESTION, passages)]
    assert all(isinstance(item, AnswerDelta) for item in items[:-1])
    assert isinstance(items[-1], Answer)
    return "".join(item.text for item in items[:-1]), items[-1]


async def get_answer(reply: str, mode: str) -> Answer:
    """Answer in one piece, or streamed in small or large pieces."""
    if mode == "whole":
        return await make_service(FakeLanguageModel(reply, 1)).answer(QUESTION)
    _, answer = await stream(make_service(FakeLanguageModel(reply, int(mode))))
    return answer


all_modes = pytest.mark.parametrize("mode", ["whole", "1", "7", "1000"])


@all_modes
async def test_cited_answer_is_returned_with_its_source(mode: str) -> None:
    answer = await get_answer("It is 18 MeV [S1].", mode)

    assert answer.answered
    assert answer.text == "It is 18 MeV [S1]."
    assert [(s.source_id, s.file_name, s.pages) for s in answer.sources] == [("S1", "paper.pdf", (2,))]


@all_modes
async def test_partial_answer_is_kept(mode: str) -> None:
    answer = await get_answer("The energy is 18 MeV [S1]. For the cost: NOT_FOUND", mode)

    assert answer.answered
    assert answer.text == "The energy is 18 MeV [S1]. For the cost: not found in the documents"
    assert [s.source_id for s in answer.sources] == ["S1"]


@all_modes
@pytest.mark.parametrize(
    "reply",
    [
        "NOT_FOUND",
        "  NOT_FOUND.",
        "[NOT_FOUND]",
        "**NOT_FOUND**",
        "NOT_FOUND. The sources [S1] only discuss energy.",
        "The sources do not say. NOT_FOUND",
    ],
)
async def test_reply_without_an_answer_is_not_answered(reply: str, mode: str) -> None:
    assert await get_answer(reply, mode) == Answer(NOT_FOUND_TEXT, answered=False, sources=[])


@all_modes
async def test_reply_left_blank_by_citation_checks_is_not_answered(mode: str) -> None:
    assert await get_answer("[S9]", mode) == Answer(NOT_FOUND_TEXT, answered=False, sources=[])


@all_modes
async def test_unknown_citation_is_removed(mode: str) -> None:
    answer = await get_answer("It is 18 MeV [S1, S9]. It is fast [S7].", mode)

    assert answer.text == "It is 18 MeV [S1]. It is fast."


@pytest.mark.parametrize("piece_size", [1, 7, 1000])
async def test_leading_marker_is_never_streamed(piece_size: int) -> None:
    streamed, _ = await stream(make_service(FakeLanguageModel("[NOT_FOUND]", piece_size)))

    assert streamed == ""


@pytest.mark.parametrize("piece_size", [1, 7, 1000])
async def test_streamed_text_matches_the_final_answer(piece_size: int) -> None:
    # "NOT" begins like the marker, so it is held back at first and must still be shown.
    streamed, answer = await stream(make_service(FakeLanguageModel("NOT 20 but 18 MeV [S1].", piece_size)))

    assert streamed == answer.text == "NOT 20 but 18 MeV [S1]."


async def test_language_model_is_not_called_without_passages() -> None:
    llm = FakeLanguageModel("It is 18 MeV.", 7)

    answer = await make_service(llm, found=False).answer(QUESTION)

    assert not answer.answered
    assert not llm.called


@all_modes
async def test_claim_that_does_not_match_its_source_is_flagged(mode: str) -> None:
    answer = await get_answer("It is 30 MeV [S1].", mode)

    assert answer.text == "It is 30 MeV [S1]."
    assert [(w.source_ids, w.missing) for w in answer.warnings] == [(["S1"], ["30"])]
