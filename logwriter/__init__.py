"""Biblioteca para la gestión de registros de aplicaciones."""

from .logwriter import LogWriter, LogWriterError

__all__ = [
    "LogWriter",
    "LogWriterError",
]