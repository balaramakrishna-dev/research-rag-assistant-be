"""Maps file extensions to document loaders."""

from pathlib import Path

from app.services.interfaces import DocumentLoader


class UnsupportedFileTypeError(ValueError):
    """Raised when no loader is registered for a file's extension."""


class LoaderRegistry:
    """Finds the right loader for a file by its extension, ignoring case."""

    def __init__(self, loaders: dict[str, DocumentLoader]) -> None:
        """Register the loaders.

        Args:
            loaders: Loader for each extension, including the dot, e.g. ``".pdf"``.
        """
        self._loaders = {ext.lower(): loader for ext, loader in loaders.items()}

    @property
    def supported_extensions(self) -> frozenset[str]:
        """Every extension that has a loader, in lower case."""
        return frozenset(self._loaders)

    def for_file(self, file_name: str) -> DocumentLoader:
        """Return the loader for a file.

        Args:
            file_name: File name or path. Only the extension is used.

        Raises:
            UnsupportedFileTypeError: If no loader handles the extension.
        """
        ext = Path(file_name).suffix.lower()
        try:
            return self._loaders[ext]
        except KeyError:
            raise UnsupportedFileTypeError(f"Unsupported file type: {ext or 'none'}") from None
