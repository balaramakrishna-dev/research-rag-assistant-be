import os
import psycopg
from dotenv import load_dotenv

load_dotenv()

question = "batch normalization training speed"

with psycopg.connect(os.getenv("DATABASE_URL")) as conn:
    rows = conn.execute(
        """SELECT page_number, left(content, 200), ts_rank_cd(content_tsv, query) AS score
            FROM chunks, websearch_to_tsquery('english', %s) AS query
            WHERE content_tsv @@ query
            ORDER BY score DESC
            LIMIT 3
        """,
        (question,),
    ).fetchall()

for page, text, score in rows:
    print(f"\n[page {page}] score={score:.3f}")
    print(text)