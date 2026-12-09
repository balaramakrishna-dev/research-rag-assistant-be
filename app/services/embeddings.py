from langchain_ollama import OllamaEmbeddings

class OllamaEmbedder:
    def __init__(self, model:str, base_url: str, dimension: int) -> None:
        self._client = OllamaEmbeddings(model=model, base_url=base_url)
        self._dimension = dimension

    @property
    def dimension(self) -> int:
        return self._dimension

    def embed_query(self, text: str) -> list[float]:
        return self._client.embed_query(f"search_query: {text}")

    def embed_document(self, texts: list[str]) -> list[list[float]]:
        return self._client.embed_documents([f"search_document: {text}" for text in texts])