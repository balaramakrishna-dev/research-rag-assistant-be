"""Retrieval metrics: how highly search ranks the sections that answer a question."""

import logging
from collections.abc import Sequence
from dataclasses import dataclass

logger = logging.getLogger(__name__)


@dataclass(frozen=True, slots=True)
class RetrievalMetrics:
    """Average retrieval quality over a set of questions.

    ``hit_rates`` maps k to the share of questions with a correct section in the
    top k hits. ``mrr`` is the mean reciprocal rank: 1.0 means a correct section
    always came first, and 0.5 is equivalent to it always coming second.
    """

    question_count: int
    hit_rates: dict[int, float]
    mrr: float


def first_relevant_rank[T](ranked: Sequence[T], relevant: set[T]) -> int | None:
    """Return the 1-based position of the first relevant item, or None if absent."""
    return next((rank for rank, item in enumerate(ranked, start=1) if item in relevant), None)


def summarize_ranks(ranks: Sequence[int | None], cutoffs: Sequence[int] = (1, 3, 5)) -> RetrievalMetrics:
    """Compute retrieval metrics from each question's first relevant rank.

    Args:
        ranks: One entry per question. None means no relevant hit was found.
        cutoffs: Values of k for the hit rates.

    Raises:
        ValueError: If there are no ranks to summarize.
    """
    if not ranks:
        raise ValueError("Cannot summarize an empty list of ranks")
    total = len(ranks)
    logger.debug("Summarizing ranks for %d questions", total)
    return RetrievalMetrics(
        question_count=total,
        hit_rates={k: sum(r is not None and r <= k for r in ranks) / total for k in cutoffs},
        mrr=sum(1 / r for r in ranks if r is not None) / total,
    )
