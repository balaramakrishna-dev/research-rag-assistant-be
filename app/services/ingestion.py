import hashlib
from dataclasses import dataclass
from pathlib import Path

import pymupdf

from app.models.chunk import NewChunk
from app.models.document import NewDocument
from app.repositories.chunks import ChunkRepository
from app.repositories.documents import DocumentRepository
from app.services.interfaces import Embedder, TextSplitter


@dataclass(frozen=True, slots=True)
class IngestionResult:
    document_id: int
    chunk_count: int
    skipped: bool


class IngestionService:
    def __init__(
        self,
        documents: DocumentRepository,
        chunks: ChunkRepository,
        embedder: Embedder,
        splitter: TextSplitter,
        embedding_model: str,
    ) -> None:
        self._documents = documents
        self._chunks = chunks
        self._embedder = embedder
        self._splitter = splitter
        self._embedding_model = embedding_model

    def ingest_pdf(self, file_name: str, data: bytes) -> IngestionResult:
        content_hash = hashlib.sha256(data).hexdigest()

        existing_id = self._documents.find_id_by_hash(content_hash)
        if existing_id is not None:
            return IngestionResult(existing_id, 0, skipped=True)

        # Same name, new content = new version: replace the old one.
        self._documents.delete_by_file_name(file_name)

        with pymupdf.open(stream=data, filetype="pdf") as pdf:
            title = pdf.metadata.get("title") or Path(file_name).stem
            pages = [(page.number + 1, page.get_text()) for page in pdf]

        pieces = [
            (page_number, text)
            for page_number, page_text in pages
            for text in self._splitter.split_text(page_text)
        ]
        vectors = self._embedder.embed_document([text for _, text in pieces])

        document_id = self._documents.add(NewDocument(title, file_name, content_hash))
        self._chunks.add_chunks(
            document_id,
            [
                NewChunk(i, page_number, text, vector, self._embedding_model)
                for i, ((page_number, text), vector) in enumerate(zip(pieces, vectors))
            ],
        )
        return IngestionResult(document_id, len(pieces), skipped=False)