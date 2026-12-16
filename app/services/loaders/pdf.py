"""PDF loader."""

import pymupdf

from app.models import LoadedDocument, Page


class PdfLoader:
    """Loads PDFs with PyMuPDF. Scanned pages yield no text because there is no OCR."""

    def load(self, data: bytes) -> LoadedDocument:
        """Extract the metadata title and the text of each page."""
        with pymupdf.open(stream=data, filetype="pdf") as pdf:
            return LoadedDocument(
                title=pdf.metadata.get("title") or None,
                pages=[Page(page.number + 1, page.get_text()) for page in pdf],
            )
