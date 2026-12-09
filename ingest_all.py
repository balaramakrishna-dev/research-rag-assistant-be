import os
from pathlib import Path
import pymupdf
import psycopg
from dotenv import load_dotenv
from langchain_ollama import OllamaEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter

load_dotenv()
embeddings = OllamaEmbeddings(model="nomic-embed-text")
splitter = RecursiveCharacterTextSplitter(chunk_size=800, chunk_overlap=100)

def ingest(conn, path: Path):
    exists = conn.execute(
        "SELECT 1 FROM documents WHERE file_name = %s", (path.name,)
    ).fetchone()
    if exists:
        print(f"Skip {path.name} (already saved)")
        return

    doc = pymupdf.open(path)
    title = doc.metadata.get("title") or path.stem
    doc_id = conn.execute(
        "INSERT INTO documents (title, file_name) VALUES (%s, %s) RETURNING id",
        (title, path.name),
    ).fetchone()[0]

    rows = []
    for page in doc:
        for text in splitter.split_text(page.get_text()):
            rows.append((page.number + 1, text))

    vectors = embeddings.embed_documents([t for _, t in rows])

    with conn.cursor() as cur:
        cur.executemany(
            """INSERT INTO chunks (document_id, chunk_index, page_number, content, embedding)
               VALUES (%s, %s, %s, %s, %s::vector)""",
            [(doc_id, i, p, t, str(v)) for i, ((p, t), v) in enumerate(zip(rows, vectors))],
        )
    print(f"Saved {len(rows)} chunks for {path.name}")

with psycopg.connect(os.getenv("DATABASE_URL")) as conn:
    for pdf in sorted(Path("data/papers").glob("*.pdf")):
        ingest(conn, pdf)