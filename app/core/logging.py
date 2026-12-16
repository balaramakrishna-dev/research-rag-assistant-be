"""Logging configuration. Logs are only printed to the terminal, never stored."""

from logging.config import dictConfig


def configure_logging(level: str) -> None:
    """Configure the root logger, which every module's logger inherits from.

    Modules only need ``logger = logging.getLogger(__name__)``. The level applies
    to this application's own logs. Libraries log warnings and errors only, apart
    from Uvicorn, whose request logs are kept and use the same format.

    Args:
        level: Lowest level to print, such as ``"INFO"`` or ``"DEBUG"``.
    """
    dictConfig(
        {
            "version": 1,
            "disable_existing_loggers": False,
            "formatters": {
                "terminal": {
                    "format": "%(asctime)s | %(levelname)-7s | %(name)s.%(funcName)s | %(message)s",
                    "datefmt": "%H:%M:%S",
                },
            },
            "handlers": {
                "terminal": {"class": "logging.StreamHandler", "formatter": "terminal", "stream": "ext://sys.stdout"},
            },
            "root": {"level": "WARNING", "handlers": ["terminal"]},
            "loggers": {
                "app": {"level": level},
                # Run as a script, a module is named "__main__" instead of "app.scripts.<name>".
                "__main__": {"level": level},
                # Send Uvicorn's logs through the root handler so that all lines look the same.
                "uvicorn": {"level": "INFO", "handlers": [], "propagate": True},
                "uvicorn.access": {"level": "INFO", "handlers": [], "propagate": True},
            },
        }
    )
