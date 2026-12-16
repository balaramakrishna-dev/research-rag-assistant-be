"""Document loaders that turn uploaded files into plain text pages."""

from app.services.loaders.docx import DocxLoader
from app.services.loaders.html import HtmlLoader
from app.services.loaders.pdf import PdfLoader
from app.services.loaders.registry import LoaderRegistry
from app.services.loaders.text import MarkdownLoader, TextLoader

__all__ = [
    "DocxLoader",
    "HtmlLoader",
    "LoaderRegistry",
    "MarkdownLoader",
    "PdfLoader",
    "TextLoader",
]
