"""Document ingestion: load, split, embed and store."""

import hashlib
from dataclasses import dataclass
from pathlib import Path

from app.models import NewChunk, NewDocument
from app.repositories import ChunkRepository, DocumentRepository
from app.services.chunking import SectionSplitter
from app.services.interfaces import Embedder
from app.services.loaders import LoaderRegistry


class EmptyDocumentError(ValueError):
    """Raised when a file has no extractable text, such as a scanned PDF."""


@dataclass(frozen=True, slots=True)
class IngestionResult:
    """Outcome of ingesting one file.

    ``skipped`` is True when identical content was already stored. ``document_id``
    is then the existing document and ``chunk_count`` is 0.
    """

    document_id: int
    chunk_count: int
    skipped: bool


class IngestionService:
    """Turns an uploaded file into searchable chunks."""

    def __init__(
        self,
        documents: DocumentRepository,
        chunks: ChunkRepository,
        loaders: LoaderRegistry,
        embedder: Embedder,
        splitter: SectionSplitter,
        embedding_model: str,
    ) -> None:
        """Store the collaborators used for ingestion.

        Args:
            documents: Stores documents.
            chunks: Stores chunks.
            loaders: Finds the loader for each file type.
            embedder: Creates chunk embeddings.
            splitter: Splits pages into section-labelled chunks.
            embedding_model: Model name saved with each chunk.
        """
        self._documents = documents
        self._chunks = chunks
        self._loaders = loaders
        self._embedder = embedder
        self._splitter = splitter
        self._embedding_model = embedding_model

    def ingest(self, file_name: str, data: bytes) -> IngestionResult:
        """Ingest a file, replacing any older version with the same name.

        A file whose content is already stored is skipped, even under another name.
        The caller owns the transaction and must roll back on failure, which keeps
        the old version intact.

        Args:
            file_name: File name. Its extension selects the loader.
            data: Raw file content.

        Returns:
            The stored document's ID and chunk count, and whether it was skipped.

        Raises:
            UnsupportedFileTypeError: If no loader handles the file extension.
            EmptyDocumentError: If the file has no extractable text.
        """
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
