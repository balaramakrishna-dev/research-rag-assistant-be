from pathlib import Path

from app.api.deps import build_ingestion_service
from app.db.session import pool

PAPERS_DIR = Path("data/papers")


def main() -> None:
    pool.open(wait=True)
    try:
        for pdf in sorted(PAPERS_DIR.glob("*.pdf")):
            with pool.connection() as conn:
                result = build_ingestion_service(conn).ingest_pdf(pdf.name, pdf.read_bytes())
            status = "skipped (unchanged)" if result.skipped else f"{result.chunk_count} chunks"
            print(f"{pdf.name}: {status}")
    finally:
        pool.close()


if __name__ == "__main__":
    main()