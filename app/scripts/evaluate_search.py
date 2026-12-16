"""Measure search quality on the labelled questions in ``data/eval``.

Run from the project root with ``python -m app.scripts.evaluate_search``. Add
``--rewrite`` to also search with LLM-rewritten queries. Nothing is written to
the database.
"""

import argparse
import time
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, Field, TypeAdapter

from app.api.deps import get_embedder, get_query_rewriter, get_reranker, get_search_service
from app.core.logging import configure_logging
from app.db.session import open_pool, pool
from app.repositories import ChunkRepository, DocumentRepository
from app.services.evaluation import first_relevant_rank, summarize_ranks

QUESTIONS_FILE = Path("data/eval/search_questions.json")
SEARCH_DEPTH = 10


class EvalQuestion(BaseModel):
    """A question and the sections that answer it.

    Finding any one of ``sections`` counts as correct. A null section means the
    text before the document's first heading.
    """

    question: str
    style: Literal["technical", "casual"]
    file_name: str
    sections: list[str | None] = Field(min_length=1)


def _check_labels(questions: list[EvalQuestion], stored: set[tuple[str, str | None]]) -> None:
    """Stop if a label matches no stored section, since it would score as a miss."""
    missing = {(q.file_name, s) for q in questions for s in q.sections} - stored
    if missing:
        listed = "\n".join(f"  {file_name}: {section}" for file_name, section in sorted(missing, key=str))
        raise SystemExit(f"These labels are not in the database. Re-ingest or update {QUESTIONS_FILE}:\n{listed}")


def _print_summary(label: str, ranks: list[int | None]) -> None:
    """Print one line of metrics."""
    metrics = summarize_ranks(ranks)
    rates = "  ".join(f"hit@{k} {rate:4.0%}" for k, rate in metrics.hit_rates.items())
    print(f"{label:<10} n={metrics.question_count:<3} {rates}  MRR {metrics.mrr:.2f}")


def main() -> None:
    """Search for every question, then print each rank and the overall metrics."""
    parser = argparse.ArgumentParser(description="Measure search quality on labelled questions.")
    parser.add_argument("--rewrite", action="store_true", help="also search with LLM-rewritten queries")
    args = parser.parse_args()
    configure_logging("WARNING")  # The report below is the output; a log line per search would hide it.

    questions = TypeAdapter(list[EvalQuestion]).validate_json(QUESTIONS_FILE.read_bytes())

    open_pool()
    try:
        with pool.connection() as conn:
            chunks = ChunkRepository(conn)
            file_names = DocumentRepository(conn).list_file_names()
            _check_labels(questions, {(file_names[doc_id], section) for doc_id, section in chunks.list_sections()})

            service = get_search_service(chunks, get_embedder(), get_reranker(), get_query_rewriter())
            ranks: list[int | None] = []
            started = time.perf_counter()
            for q in questions:
                result = service.search(q.question, limit=SEARCH_DEPTH, rewrite=args.rewrite)
                found = [(file_names[hit.document_id], hit.section) for hit in result.hits]
                rank = first_relevant_rank(found, {(q.file_name, section) for section in q.sections})
                ranks.append(rank)
                print(f"{rank or '-':>3}  {q.question}")
                if result.rewritten_query:
                    print(f"       -> {result.rewritten_query}")
            elapsed = time.perf_counter() - started
    finally:
        pool.close()

    print(f"\nRank of the first correct section in the top {SEARCH_DEPTH} (- = not found)")
    _print_summary("all", ranks)
    for style in ("technical", "casual"):
        _print_summary(style, [r for q, r in zip(questions, ranks, strict=True) if q.style == style])
    print(f"average time per search: {elapsed / len(questions):.1f}s")


if __name__ == "__main__":
    main()
