from langchain_ollama import ChatOllama

llm = ChatOllama(model="mistral", temprature=0)

response = llm.invoke("Expalin RAG in one scentence")
print(response)
print(response.content)