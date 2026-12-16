"""Ingest every PDF in ``data/papers``.

Run from the project root with ``python -m app.scripts.ingest_all``.
"""

import logging
from pathlib import Path

from app.api.deps import build_ingestion_service
from app.core.config import settings
from app.core.exceptions import AppError
from app.core.logging import configure_logging
from app.db.session import open_pool, pool

logger = logging.getLogger(__name__)

PAPERS_DIR = Path("data/papers")


def main() -> None:
    """Ingest each PDF in its own transaction and log the outcome.

    Unchanged files are skipped. A file that fails is reported and does not stop the
    run, but the script then exits with status 1.
    """
    configure_logging(settings.log_level)
    open_pool()
    failures = 0
    try:
        papers = sorted(PAPERS_DIR.glob("*.pdf"))
        if not papers:
            logger.warning("No PDFs found in %s", PAPERS_DIR.resolve())
        for pdf in papers:
            try:
                with pool.connection() as conn:
                    result = build_ingestion_service(conn).ingest(pdf.name, pdf.read_bytes())
            except (AppError, OSError) as exc:
                failures += 1
                logger.error("%s: failed (%s)", pdf.name, exc)
                continue
            status = "skipped (unchanged)" if result.skipped else f"{result.chunk_count} chunks"
            logger.info("%s: %s", pdf.name, status)
    finally:
        pool.close()
    if failures:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
