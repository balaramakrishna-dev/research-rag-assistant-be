"""Word document loader."""

import logging
from collections.abc import Iterator
from io import BytesIO
from zipfile import BadZipFile, ZipFile

from docx import Document
from docx.document import Document as WordDocument
from docx.table import Table

from app.core.exceptions import InvalidDocumentError
from app.models import LoadedDocument
from app.services.loaders.blocks import Block, to_page

logger = logging.getLogger(__name__)

_MAIN_PART = "word/document.xml"
_MAX_UNPACKED_BYTES = 200 * 1024 * 1024


class DocxLoader:
    """Loads ``.docx`` files, including tables. Heading styles become sections."""

    def accepts(self, data: bytes) -> bool:
        """Return whether the content is a Word document, not just any ZIP file."""
        try:
            with ZipFile(BytesIO(data)) as archive:
                return _MAIN_PART in archive.namelist()
        except BadZipFile:
            return False

    def load(self, data: bytes) -> LoadedDocument:
        """Extract the title and all text. Page breaks are not read, so all text is page 1.

        Raises:
            InvalidDocumentError: If the file unpacks to an unreasonable size.
        """
        with ZipFile(BytesIO(data)) as archive:
            # A .docx is a ZIP file, so a small upload could expand to fill the memory.
            if sum(part.file_size for part in archive.infolist()) > _MAX_UNPACKED_BYTES:
                raise InvalidDocumentError("The Word document is too large when unpacked")

        document = Document(BytesIO(data))
        page = to_page(_docx_blocks(document))
        logger.debug("Loaded DOCX with %d characters", len(page.text))
        return LoadedDocument(title=document.core_properties.title or None, pages=[page])


def _docx_blocks(document: WordDocument) -> Iterator[Block]:
    """Yield paragraphs and tables in the order they appear."""
    for item in document.iter_inner_content():
        if isinstance(item, Table):
            yield Block("\n".join(" | ".join(cell.text.strip() for cell in row.cells) for row in item.rows))
        else:
            style = item.style.name if item.style and item.style.name else ""
            yield Block(item.text, is_heading=style.startswith("Heading"))
