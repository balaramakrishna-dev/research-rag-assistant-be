import hashlib
from dataclasses import dataclass
from pathlib import Path

from app.models.chunk import NewChunk
from app.models.document import NewDocument
from app.repositories.chunks import ChunkRepository
from app.repositories.documents import DocumentRepository
from app.services.interfaces import Embedder
from app.services.loaders.registry import LoaderRegistry
from app.services.chunking import SectionSplitter


class EmptyDocumentError(ValueError):
    pass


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
        loaders: LoaderRegistry,
        embedder: Embedder,
        splitter: SectionSplitter,
        embedding_model: str,
    ) -> None:
        self._documents = documents
        self._chunks = chunks
        self._loaders = loaders
        self._embedder = embedder
        self._splitter = splitter
        self._embedding_model = embedding_model

    def ingest(self, file_name: str, data: bytes) -> IngestionResult:
        # Resolve the loader first: unsupported files fail before any DB work.
        loader = self._loaders.for_file(file_name)

        content_hash = hashlib.sha256(data).hexdigest()
        existing_id = self._documents.find_id_by_hash(content_hash)
        if existing_id is not None:
            return IngestionResult(existing_id, 0, skipped=True)

        loaded = loader.load(data)
        title = loaded.title or Path(file_name).stem

        pieces = self._splitter.split(loaded.pages)
        if not pieces:
            # Storing it would make the hash check skip every later upload.
            raise EmptyDocumentError(f"No extractable text in {file_name}")

        vectors = self._embedder.embed_document([p.text for p in pieces])

        chunks = [
            NewChunk(
                chunk_index=i,
                page_number=piece.page_number,
                section=piece.section,
                content=piece.text,
                embedding=vector,
                embedding_model=self._embedding_model,
            )
            for i, (piece, vector) in enumerate(zip(pieces, vectors, strict=True))
        ]

        # Same name, new content = new version: replace the old one.
        self._documents.delete_by_file_name(file_name)
        document_id = self._documents.add(NewDocument(title, file_name, content_hash))
        self._chunks.add_chunks(document_id, chunks)
        return IngestionResult(document_id, len(pieces), skipped=False)