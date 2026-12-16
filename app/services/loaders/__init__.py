"""Document loaders that turn uploaded files into plain text pages."""

from app.services.loaders.docx import DocxLoader
from app.services.loaders.html import HtmlLoader
from app.services.loaders.pdf import PdfLoader
from app.services.loaders.registry import LoaderRegistry, UnsupportedFileTypeError
from app.services.loaders.text import TextLoader

__all__ = [
    "DocxLoader",
    "HtmlLoader",
    "LoaderRegistry",
    "PdfLoader",
    "TextLoader",
    "UnsupportedFileTypeError",
]
