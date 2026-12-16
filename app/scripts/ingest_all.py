"""Ingest every supported document in ``data/papers``.

Run from the project root with ``python -m app.scripts.ingest_all``.
"""

import logging
from pathlib import Path

from app.api.deps import build_ingestion_service, get_loader_registry
from app.core.config import settings
from app.core.exceptions import AppError
from app.core.logging import configure_logging
from app.db.session import open_pool, pool

logger = logging.getLogger(__name__)

PAPERS_DIR = Path("data/papers")


def main() -> None:
    """Ingest each document in its own transaction and log the outcome.

    Unchanged files are skipped. A file that fails is reported and does not stop the
    run, but the script then exits with status 1.
    """
    configure_logging(settings.log_level)
    open_pool()
    failures = 0
    try:
        supported = get_loader_registry().supported_extensions
        papers = sorted(path for path in PAPERS_DIR.glob("*") if path.suffix.lower() in supported)
        if not papers:
            logger.warning("No supported documents found in %s", PAPERS_DIR.resolve())
        for paper in papers:
            try:
                with pool.connection() as conn:
                    result = build_ingestion_service(conn).ingest(paper.name, paper.read_bytes())
            except (AppError, OSError) as exc:
                failures += 1
                logger.error("%s: failed (%s)", paper.name, exc)
                continue
            status = "skipped (unchanged)" if result.skipped else f"{result.chunk_count} chunks"
            logger.info("%s: %s", paper.name, status)
    finally:
        pool.close()
    if failures:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
