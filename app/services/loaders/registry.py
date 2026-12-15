from pathlib import Path

from app.services.interfaces import DocumentLoader


class UnsupportedFileTypeError(ValueError):
    pass


class LoaderRegistry:
    def __init__(self, loaders: dict[str, DocumentLoader]) -> None:
        self._loaders = {ext.lower(): loader for ext, loader in loaders.items()}

    @property
    def supported_extensions(self) -> frozenset[str]:
        return frozenset(self._loaders)

    def for_file(self, file_name: str) -> DocumentLoader:
        ext = Path(file_name).suffix.lower()
        try:
            return self._loaders[ext]
        except KeyError:
            raise UnsupportedFileTypeError(f"Unsupported file type: {ext or 'none'}") from None