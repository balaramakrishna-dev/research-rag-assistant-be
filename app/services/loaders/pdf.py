import pymupdf

from app.models.document import LoadedDocument, Page


class PdfLoader:
    def load(self, data: bytes) -> LoadedDocument:
        with pymupdf.open(stream=data, filetype="pdf") as pdf:
            return LoadedDocument(
                title=pdf.metadata.get("title") or None,
                pages=[Page(page.number + 1, page.get_text()) for page in pdf],
            )