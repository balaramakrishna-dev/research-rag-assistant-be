from io import BytesIO
from docx import Document

from app.models.document import LoadedDocument, Page

class DocxLoader:
    def load(self, data: bytes) -> LoadedDocument:
        doc = Document(BytesIO(data))
        text = "\n\n".join(p.text for p in doc.paragraphs if p.text.strip())
        return LoadedDocument(
            title=doc.core_properties.title or None,
            pages=[Page(1, text)]
        )