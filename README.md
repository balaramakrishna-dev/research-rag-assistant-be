# Research RAG Assistant (Backend)

[![Tests](https://github.com/balaramakrishna-dev/research-rag-assistant-be/actions/workflows/tests.yml/badge.svg)](https://github.com/balaramakrishna-dev/research-rag-assistant-be/actions/workflows/tests.yml)

Ask questions about your own research papers and get answers with citations to the file, section and page they came from.

This is a Retrieval-Augmented Generation (RAG) API built with **FastAPI**, **PostgreSQL** (pgvector and BM25) and **Ollama**. With the default settings, documents, questions and answers are all processed on your own machine. Google Gemini can be used for answers instead.

<img width="3020" height="1698" alt="research-rag-architecture" src="https://github.com/user-attachments/assets/cea08345-5246-45e0-b447-676c9a8c1151" />


## Contents

- [Features](#features)
- [How it works](#how-it-works)
- [Tech stack](#tech-stack)
- [Setup](#setup)
- [Running the app](#running-the-app)
- [API examples](#api-examples)
- [Configuration](#configuration)
- [Search quality](#search-quality)
- [Tests](#tests)
- [Project structure](#project-structure)
- [Design decisions](#design-decisions)
- [Troubleshooting](#troubleshooting)
- [Limitations and roadmap](#limitations-and-roadmap)

## Features

- **Hybrid search:** combines vector search (meaning) with BM25 (exact words), then reranks the results with a cross-encoder.
- **Answers with citations:** each `[S1]` in an answer links to a source with its file, section, pages and text. Citations of sources that don't exist are removed.
- **Citation warnings:** a cited sentence is flagged if it has a number or name that its sources don't contain.
- **Says when it doesn't know:** the model is told to use only the retrieved text, and the API returns `answered: false` when it finds no answer there.
- **Streaming:** answers can be sent as they are written, using server-sent events.
- **Conversation memory:** follow-ups such as "which material was used for it?" are understood from earlier questions.
- **Many file types:** PDF, Word (`.docx`), HTML, Markdown and plain text.
- **Section-aware chunking:** chunks never cross a section or page boundary, and each one keeps its section heading.
- **Background uploads:** uploads return at once with a job ID for checking progress.
- **Document versioning:** identical files are skipped, and a new version of a file replaces the old one. If processing fails, the old version stays.
- **Query rewriting (optional):** the LLM can turn a casual question into a more technical search query.
- **Search evaluation:** a labelled question set and a script measure hit rate and MRR.

## How it works

### Adding a document

```mermaid
flowchart LR
    A[Upload] --> B[Check type,<br/>size and content]
    B --> C[Create job<br/>return 202]
    C --> D[Extract text]
    D --> E[Split by section]
    E --> F[Create embeddings]
    F --> G[(PostgreSQL)]
```

### Answering a question

```mermaid
flowchart LR
    Q[Question] --> V[Vector search]
    Q --> K[BM25 search]
    V --> F[Reciprocal<br/>rank fusion]
    K --> F
    F --> R[Cross-encoder<br/>reranking]
    R --> N[Add neighbouring<br/>chunks]
    N --> L[LLM]
    L --> C[Check citations]
    C --> A[Answer and sources]
```

1. The question is searched by meaning and by keyword, taking up to 20 chunks from each.
2. Reciprocal rank fusion merges the two lists, and a cross-encoder reranks the best 20.
3. The top 5 chunks are joined with their neighbours from the same section, so the LLM reads continuous passages.
4. The LLM answers from those passages only, and its citations are checked before the answer is returned.

## Tech stack

| Area | Technology |
|---|---|
| API | FastAPI, Pydantic, Uvicorn |
| Database | PostgreSQL through [ParadeDB](https://www.paradedb.com/) (`pgvector` with HNSW, `pg_search` for BM25) |
| Database access | psycopg 3 with a connection pool, hand-written SQL |
| Migrations | Alembic |
| Embeddings | `nomic-embed-text` on Ollama (768 dimensions) |
| Reranker | `cross-encoder/ms-marco-MiniLM-L-6-v2` (sentence-transformers) |
| LLM | Mistral on Ollama, or Google Gemini |
| File parsing | PyMuPDF, python-docx, Beautiful Soup |

## Setup

### 1. Requirements

- Python 3.14 (the version used for development)
- [Docker](https://www.docker.com/)
- [Ollama](https://ollama.com/)
- About 5 GB of disk space for the Ollama models, plus space for Python packages (including PyTorch) and the database image

### 2. Get the code

```bash
git clone https://github.com/balaramakrishna-dev/research-rag-assistant-be.git
cd research-rag-assistant-be
```

### 3. Install the Python packages

Windows (PowerShell):

```powershell
python -m venv venv
venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Linux or macOS:

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### 4. Start the database

Replace `your_password` with your own password:

```bash
docker run -d --name pd -e POSTGRES_PASSWORD=your_password -p 5433:5432 -v pgdata:/var/lib/postgresql paradedb/paradedb:latest
```

To start it again later, run `docker start pd`.

### 5. Download the models

```bash
ollama pull nomic-embed-text
ollama pull mistral
```

The reranker is downloaded from Hugging Face the first time it is used.

### 6. Create the `.env` file

Create a file named `.env` in the project root. Only the database URL is required:

```env
DATABASE_URL=postgresql://postgres:your_password@localhost:5433/postgres
```

### 7. Create the tables

```bash
alembic upgrade head
```

## Running the app

Load the sample papers from `data/papers` (optional):

```bash
python -m app.scripts.ingest_all
```

Start the API:

```bash
uvicorn app.main:app --reload
```

Open <http://localhost:8000/docs> to try every endpoint in the browser.

To check that the API can reach the database, open <http://localhost:8000/api/v1/health>:

```json
{"status": "ok", "database": "ok"}
```

## API examples

| Method | Path | Purpose |
|---|---|---|
| `GET` | `/api/v1/health` | Check the API and database |
| `POST` | `/api/v1/documents/upload` | Upload a document |
| `GET` | `/api/v1/documents/uploads/{job_id}` | Check an upload |
| `POST` | `/api/v1/search` | Search for relevant chunks |
| `POST` | `/api/v1/answers` | Ask a question |
| `POST` | `/api/v1/answers/stream` | Ask a question and stream the answer |
| `GET` | `/api/v1/conversations/{conversation_id}` | Read a conversation |
| `DELETE` | `/api/v1/conversations/{conversation_id}` | Delete a conversation |

The commands below use Bash syntax. In PowerShell, the `/docs` page is easier. Long responses are shortened with `...`.

### Upload a document

```bash
curl -F "file=@data/papers/electron.pdf" http://localhost:8000/api/v1/documents/upload
```

Response, `202 Accepted`:

```json
{
  "job_id": "34b621be-d7ff-4753-9dc7-7c6c31e8206c",
  "file_name": "electron.pdf",
  "status": "processing"
}
```

Use the `job_id` to check the result:

```bash
curl http://localhost:8000/api/v1/documents/uploads/34b621be-d7ff-4753-9dc7-7c6c31e8206c
```

```json
{
  "job_id": "34b621be-d7ff-4753-9dc7-7c6c31e8206c",
  "file_name": "electron.pdf",
  "status": "completed",
  "document_id": 7,
  "chunk_count": 0,
  "skipped": true,
  "error": null,
  "created_at": "2026-12-16T13:42:38.026830Z",
  "finished_at": "2026-12-16T13:42:38.176390Z"
}
```

This file was already stored, so it was skipped. For a new file, `skipped` is `false` and `chunk_count` is the number of chunks stored.

### Search

```bash
curl http://localhost:8000/api/v1/search \
  -H "Content-Type: application/json" \
  -d '{"query": "How were the 18 MeV protons degraded to lower energies?", "limit": 2}'
```

```json
{
  "query": "How were the 18 MeV protons degraded to lower energies?",
  "rewritten_query": null,
  "hits": [
    {
      "chunk_id": 538,
      "document_id": 9,
      "page_number": 2,
      "section": "2.2. Beam Energy Degradation",
      "content": "The 18 MeV protons extracted from the cyclotron were\ndegraded to the relevant energy range using a stack of\naluminium foils. ...",
      "score": 7.69256067276001
    },
    {
      "chunk_id": 564,
      "document_id": 9,
      "page_number": 6,
      "section": "2.5. Activity Induced Due to Protons Above",
      "content": "Threshold\nSince the degraded proton energy spectrum is no longer\nmono energetic, ...",
      "score": 3.575468063354492
    }
  ]
}
```

Optional fields:

- `document_ids`: search only these documents, for example `[9]`.
- `rewrite`: set to `true` to also search with an LLM-rewritten query.

### Ask a question

```bash
curl http://localhost:8000/api/v1/answers \
  -H "Content-Type: application/json" \
  -d '{"question": "How were the 18 MeV protons degraded to lower energies?"}'
```

Response from Mistral:

```json
{
  "question": "How were the 18 MeV protons degraded to lower energies?",
  "answer": "The 18 MeV protons were degraded to lower energies using a stack of aluminium foils [S1].",
  "answered": true,
  "sources": [
    {
      "source_id": "S1",
      "document_id": 9,
      "file_name": "Sub-Threshold.pdf",
      "section": "2.2. Beam Energy Degradation",
      "pages": [2, 3],
      "content": "The 18 MeV protons extracted from the cyclotron were\ndegraded to the relevant energy range using a stack of\naluminium foils. ..."
    }
  ],
  "warnings": [],
  "conversation_id": "2b45df82-976a-4b26-b0b3-8b6a48e83ed2"
}
```

`warnings` lists cited sentences to double-check. For example, if the answer said 30 MeV and the source didn't:

```json
{"sentence": "The protons had an energy of 30 MeV.", "source_ids": ["S1"], "missing": ["30"]}
```

This is a quick text comparison of numbers and names. It can't detect reversed meanings, wrong ordinary words, or a wrong number that appears elsewhere in the source, such as in a table. So an empty list doesn't prove that the answer is correct.

If the documents don't contain the answer, the response has `"answered": false`, an empty `sources` list and this text: `The documents do not contain an answer to this question.`

### Ask a follow-up

Send the `conversation_id` from the previous answer:

```json
{
  "question": "Which material was used for it?",
  "conversation_id": "2b45df82-976a-4b26-b0b3-8b6a48e83ed2"
}
```

The answer understands that "it" means the energy degradation:

```json
{
  "question": "Which material was used for it?",
  "answer": "The material used for degrading the protons to lower energies was aluminium. [S1]",
  "answered": true,
  "sources": [ ... ],
  "warnings": [],
  "conversation_id": "2b45df82-976a-4b26-b0b3-8b6a48e83ed2"
}
```

### Stream an answer

`POST /api/v1/answers/stream` takes the same input and returns server-sent events. This is the follow-up above, streamed:

```text
event: delta
data: {"text":"The"}

event: delta
data: {"text":" material"}

...

event: done
data: {"question":"Which material was used for it?","answer":"The material used ... was aluminium. [S1]","answered":true,"sources":[...],"warnings":[],"conversation_id":"2b45df82-976a-4b26-b0b3-8b6a48e83ed2"}
```

The `done` event holds the final, checked answer. If the model fails partway, an `error` event is sent instead.

### Errors

Every error has a `detail` field. For example, uploading an `.exe` file returns `415`:

```json
{"detail": "Supported types: .docx, .htm, .html, .md, .pdf, .txt"}
```

| Status | Meaning |
|---|---|
| `400` | The file is empty or its name is invalid |
| `404` | The upload or conversation does not exist |
| `413` | The file is larger than the limit (20 MB by default) |
| `415` | The file type is not supported, or the content does not match it |
| `422` | The request is invalid |
| `503` | The database, embedding model, reranker or LLM is unavailable |

## Configuration

Settings are read from environment variables or `.env`. These are the most useful ones; the full list is in [`app/core/config.py`](app/core/config.py).

| Variable | Default | Description |
|---|---|---|
| `DATABASE_URL` | required | PostgreSQL connection URL |
| `OLLAMA_BASE_URL` | `http://localhost:11434` | Ollama server |
| `LLM_PROVIDER` | `ollama` | `ollama` or `gemini` |
| `LLM_MODEL` | `mistral` | Ollama model for answers and query rewriting |
| `LLM_TIMEOUT_SECONDS` | `120` | How long to wait for the LLM |
| `GEMINI_API_KEY` | none | Required for Gemini |
| `GEMINI_MODEL` | none | Required for Gemini |
| `ANSWER_HIT_LIMIT` | `5` | Search hits used for each answer |
| `ANSWER_NEIGHBORS` | `1` | Chunks added on each side of a hit |
| `CONVERSATION_HISTORY_TURNS` | `2` | Earlier turns given to the LLM |
| `CHUNK_SIZE` / `CHUNK_OVERLAP` | `800` / `200` | Chunk size and overlap, in characters |
| `MAX_UPLOAD_BYTES` | `20971520` | Largest upload allowed (20 MB) |
| `LOG_LEVEL` | `INFO` | `DEBUG`, `INFO`, `WARNING` or `ERROR` |

### Using Gemini

```env
LLM_PROVIDER=gemini
GEMINI_API_KEY=your_api_key
GEMINI_MODEL=your_gemini_model
```

With Gemini, questions, recent conversation turns and the retrieved passages are sent to Google. Ollama is still needed for embeddings.

## Search quality

`data/eval/search_questions.json` has 22 questions about the sample papers, each labelled with the sections that answer it. Run the evaluation with:

```bash
python -m app.scripts.evaluate_search
```

Results on 16 December 2026, without query rewriting:

| Questions | Count | hit@1 | hit@3 | hit@5 | MRR |
|---|---|---|---|---|---|
| All | 22 | 59% | 73% | 91% | 0.70 |
| Technical | 14 | 71% | 86% | 100% | 0.80 |
| Casual | 8 | 38% | 50% | 75% | 0.53 |

*hit@5* is the share of questions with a correct section in the top 5 results. *MRR* is higher when the correct section ranks closer to the top. The set is small, so treat these numbers as a baseline for comparing changes. They measure search only, not the quality of the answers.

## Tests

```bash
python -m pytest
```

The tests use fakes, so they need no database, Ollama or `.env` file. They currently cover how model replies become answers: citations, citation warnings, partial answers, "no answer" replies and streaming. GitHub Actions runs them on every pull request and every push to `main`.

## Project structure

```text
app/
├── api/            Routes, dependency wiring (deps.py), error handling, background jobs
├── core/           Settings, exceptions, logging
├── db/             Connection pool
├── models/         Internal data classes
├── repositories/   All SQL queries on the app's tables
├── schemas/        API request and response models
├── scripts/        Bulk ingestion and search evaluation
├── services/       Ingestion, search, answers, conversations
│   └── loaders/    One loader per file type
└── main.py         Application entry point
data/
├── eval/           Labelled questions for measuring search
└── papers/         Sample papers
migrations/         Alembic migrations
tests/              Automated tests
```

## Design decisions

- **One database for everything.** PostgreSQL stores the documents, vectors, keyword index, jobs and conversations, so a document and its chunks are saved in a single transaction.
- **Rank fusion instead of mixing scores.** Vector and BM25 scores are on different scales, so results are merged by rank position.
- **Models run without holding a connection.** Search and answers release the database connection before calling a slow model, so waiting requests don't use up the pool.
- **Swappable models.** The embedder, reranker, query rewriter and LLM sit behind Python Protocols and are chosen in one place, `app/api/deps.py`.
- **Interrupted uploads are detected.** Running jobs hold a PostgreSQL advisory lock. At startup, unfinished jobs without a lock are marked as failed.
- **Citations are checked while streaming.** A citation split across two pieces, such as `[S` and `1]`, is held back until it is complete.

## Troubleshooting

**`relation "ingestion_jobs" does not exist`**
The database tables are out of date. Run `alembic upgrade head`.

**The app can't connect to the database at startup**
Run `docker start pd`, and check that the password and port in `DATABASE_URL` are correct.

**`503: The language model is unavailable`**
Check that Ollama is running and that `ollama list` shows `mistral`. On a computer without a GPU, the model may need more than the default 120 seconds. Set a longer timeout in `.env`, such as `LLM_TIMEOUT_SECONDS=600`, or lower `ANSWER_HIT_LIMIT` to give the model less to read.

**The first search is slow**
The reranker is loaded, and downloaded if needed, on first use. Later searches are faster.

**Changing the chunk size or embedding model has no effect**
Files that are already stored are skipped. To process them again, delete the stored documents and re-ingest. This removes **all** documents, including any you uploaded, and clears the upload history:

```bash
docker exec pd psql -U postgres -c "TRUNCATE documents CASCADE"
python -m app.scripts.ingest_all
```

A different embedding model must produce 768-dimension vectors, or the database column must be changed too.

## Limitations and roadmap

Current limitations:

- There is no authentication or rate limiting, so don't expose the API to the internet.
- Scanned PDFs are not supported because there is no OCR.
- PDF headings are found by pattern, so unusual ones can be missed.
- Documents can't be listed or deleted through the API yet.
- Citation warnings compare only numbers and names, not meaning.
- Search returns at most 20 results, even if `limit` is higher.
- Each upload holds a database connection while it is processed, so many uploads at once can use up the pool.

Planned:

- [ ] Tests for search, chunking and the API
- [ ] Checking the meaning of cited claims, not only their numbers and names
- [ ] Answer quality evaluation with RAGAS
- [ ] HyDE and parent-child retrieval
- [ ] Authentication, rate limiting and caching
- [ ] Docker Compose setup
- [ ] Tracing with Langfuse
