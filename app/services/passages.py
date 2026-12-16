"""Merges neighbouring chunks into continuous passages for the LLM."""

import logging
from collections.abc import Sequence

from app.models import ContextChunk, Passage

logger = logging.getLogger(__name__)

_MIN_OVERLAP = 20


def build_passages(chunks: Sequence[ContextChunk], ranked_ids: Sequence[int]) -> list[Passage]:
    """Merge consecutive chunks of the same section, most relevant passage first.

    Args:
        chunks: Search hits and their neighbours, ordered by document and chunk index.
        ranked_ids: Chunk IDs of the search hits, best first.

    Returns:
        Passages numbered S1, S2 and so on, ordered by their best hit.
    """
    groups: list[list[ContextChunk]] = []
    for chunk in chunks:
        if groups and _follows(groups[-1][-1], chunk):
            groups[-1].append(chunk)
        else:
            groups.append([chunk])

    rank = {chunk_id: position for position, chunk_id in enumerate(ranked_ids)}
    groups.sort(key=lambda group: min(rank.get(chunk.chunk_id, len(rank)) for chunk in group))
    logger.debug("Merged %d chunks into %d passages", len(chunks), len(groups))
    return [_to_passage(f"S{number}", group) for number, group in enumerate(groups, start=1)]


def _follows(previous: ContextChunk, chunk: ContextChunk) -> bool:
    """Return whether a chunk directly continues the previous one in the same section."""
    return (
        chunk.document_id == previous.document_id
        and chunk.section == previous.section
        and chunk.chunk_index == previous.chunk_index + 1
    )


def _to_passage(source_id: str, group: list[ContextChunk]) -> Passage:
    """Join a group of consecutive chunks into one passage."""
    first = group[0]
    content = first.content
    for chunk in group[1:]:
        content = _join(content, chunk.content)
    pages = tuple(sorted({chunk.page_number for chunk in group}))
    return Passage(source_id, first.document_id, first.file_name, first.section, pages, content)


def _join(left: str, right: str) -> str:
    """Join two texts, dropping the overlap the splitter repeats between chunks."""
    for size in range(min(len(left), len(right)), _MIN_OVERLAP - 1, -1):
        if left.endswith(right[:size]):
            return left + right[size:]
    return f"{left}\n{right}"
