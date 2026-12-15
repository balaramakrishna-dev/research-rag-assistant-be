from app.models.document import LoadedDocument, Page

class TextLoader:
    def load(self, data: bytes) -> LoadedDocument:
        text = data.decode("utf-8", errors="replace")
        return LoadedDocument(title=None, pages=[Page(1, text)])