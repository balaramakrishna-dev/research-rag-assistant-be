from langchain_ollama import OllamaEmbeddings

embeddings = OllamaEmbeddings(model="nomic-embed-text")

vector = embeddings.embed_query("What is retrival augmented generation?")
print(len(vector))
print(vector[:5])

