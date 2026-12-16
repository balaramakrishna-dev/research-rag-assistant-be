"""Word document loader."""

from io import BytesIO
from docx import Document

from app.models import LoadedDocument, Page

class DocxLoader:
    """Loads ``.docx`` files. Only body paragraphs are read, so table text is ignored."""

    def load(self, data: bytes) -> LoadedDocument:
        """Extract the title and all paragraphs. Page breaks are not read, so all text is page 1."""
        doc = Document(BytesIO(data))
        text = "\n\n".join(p.text for p in doc.paragraphs if p.text.strip())
        return LoadedDocument(
            title=doc.core_properties.title or None,
            pages=[Page(1, text)]
        )
