"""Embedding client backed by Ollama."""

from langchain_ollama import OllamaEmbeddings

class OllamaEmbedder:
    """Creates embeddings with a local Ollama model.

    Adds the ``search_query:`` and ``search_document:`` prefixes that
    nomic-embed-text expects. Queries and documents must use the right one for
    their vectors to match well.
    """

    def __init__(self, model:str, base_url: str, dimension: int) -> None:
        """Create the Ollama client.

        Args:
            model: Ollama embedding model name.
            base_url: URL of the Ollama server.
            dimension: Vector length the model produces.
        """
        self._client = OllamaEmbeddings(model=model, base_url=base_url)
        self._dimension = dimension

    @property
    def dimension(self) -> int:
        """Length of the vectors this embedder produces."""
        return self._dimension

    def embed_query(self, text: str) -> list[float]:
        """Embed a search query."""
        return self._client.embed_query(f"search_query: {text}")

    def embed_document(self, texts: list[str]) -> list[list[float]]:
        """Embed document texts, returning one vector per text in the same order."""
        return self._client.embed_documents([f"search_document: {text}" for text in texts])
