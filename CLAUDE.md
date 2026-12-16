You are helping me build a production-grade RAG backend in this repo (research-rag-assistant-be). Read the codebase first and confirm it matches the summary below before changing anything.

## Rules
- Production quality: SOLID, small focused classes, dependency injection via Protocols, no hidden globals.
- Strict FastAPI conventions (official full-stack template style): app/{core,db,api,models,repositories,services,schemas}, routers aggregated in app/api/router.py under /api/v1, Annotated deps in app/api/deps.py (the composition root).
- Never guess names. Read the existing files and reuse the exact class, method and field names.
- Work one step at a time: explain the why briefly, make the change, tell me how to test it, then wait for my "next".
- Don't commit unless I ask. Install packages only when a step needs them, then update requirements.txt.

## Environment
- Python 3.14.7 (venv). Run: uvicorn app.main:app --reload.
- Postgres = ParadeDB Docker container "pd" on port 5433 (pg_search BM25 + pgvector). Settings come from .env via app/core/config.py.
- Ollama locally: mistral (LLM), nomic-embed-text (768-dim embeddings with search_query:/search_document: prefixes). Gemini API key is in settings for later.
- Migrations: Alembic with hand-written raw-SQL revisions (target_metadata=None).
- I develop on a Windows laptop and a GCP Ubuntu VM.

## Built so far
- psycopg ConnectionPool + get_connection; ChunkRepository (vector_search, keyword_search via BM25 @@@, SearchFilters by document_ids), DocumentRepository (find_id_by_hash, add, delete_by_file_name).
- HybridSearchService: reciprocal rank fusion of vector + BM25, then CrossEncoderReranker (sentence-transformers, lazy import). POST /api/v1/search.
- Ingestion: IngestionService(documents, chunks, loaders, embedder, splitter, embedding_model).ingest(file_name, data). It uses content-hash versioning and replaces an older version with the same name. LoaderRegistry by extension: PDF (pymupdf), TXT/MD, DOCX (python-docx), HTML (bs4). POST /api/v1/documents/upload (202 + BackgroundTasks, own pool connection). Script: python -m app.scripts.ingest_all.
- Section-aware chunking (just added): chunks.section column migration, SectionSplitter in app/services/chunking.py (regex heading detection, wraps the RecursiveCharacterTextSplitter 800/200), NewChunk.section, and add_chunks inserts section.

## Next task
1. Re-ingest (TRUNCATE documents CASCADE; python -m app.scripts.ingest_all), then show the sections detected per document (SQL count by document and section). Help me tune the heading regex if the results look wrong.
2. Then continue the roadmap in order:
   - P3: query rewriting, HyDE, parent-child retrieval
   - P4: answer generation with citations (file, section, page), streaming, switchable Mistral/Gemini LLM, conversation memory
   - P5: evaluation (recall@k, MRR, RAGAS)
   - P6: caching, rate limiting, auth, pytest, CI, Docker Compose, Langfuse tracing