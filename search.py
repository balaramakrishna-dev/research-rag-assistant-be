import os
import psycopg
from dotenv import load_dotenv
from langchain_ollama import OllamaEmbeddings

load_dotenv()
embeddings = OllamaEmbeddings(model="nomic-embed-text")

question = "What problem does normalization solve?"
q_vector = embeddings.embed_query(question)

with psycopg.connect(os.getenv("DATABASE_URL")) as conn:
    rows = conn.execute(
        """SELECT page_number, left(content, 200),
                          embedding <=> %s::vector AS distance
                   FROM chunks
                   ORDER BY distance
                   LIMIT 3""",
        (str(q_vector),),
    ).fetchall()

for page, text, dist in rows:
    print(f"\n[page {page}] distance={dist:.3f}")
    print(text)