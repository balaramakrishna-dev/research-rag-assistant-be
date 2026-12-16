"""PDF loader."""

import logging

import pymupdf

from app.core.exceptions import InvalidDocumentError
from app.models import LoadedDocument, Page

logger = logging.getLogger(__name__)

_SIGNATURE = b"%PDF-"
_SIGNATURE_WINDOW = 1024  # PDF readers accept a signature anywhere in the first 1024 bytes.


class PdfLoader:
    """Loads PDFs with PyMuPDF. Scanned pages yield no text because there is no OCR."""

    def accepts(self, data: bytes) -> bool:
        """Return whether the content has a PDF signature."""
        return _SIGNATURE in data[:_SIGNATURE_WINDOW]

    def load(self, data: bytes) -> LoadedDocument:
        """Extract the metadata title and the text of each page.

        Raises:
            InvalidDocumentError: If the PDF needs a password.
        """
        with pymupdf.open(stream=data, filetype="pdf") as pdf:
            if pdf.needs_pass:
                raise InvalidDocumentError("The PDF is password-protected")
            pages = [Page(page.number + 1, page.get_text()) for page in pdf]
            logger.debug("Loaded PDF with %d pages", len(pages))
            return LoadedDocument(title=pdf.metadata.get("title") or None, pages=pages)
