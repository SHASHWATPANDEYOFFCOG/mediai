from __future__ import annotations

from pathlib import Path
from typing import Protocol, runtime_checkable

from app.services.parsing.models import ParsedDocument


class ParsingError(Exception):
    """Raised when a document cannot be parsed by the selected backend."""


@runtime_checkable
class DocumentParser(Protocol):
    """The parsing contract. Any backend (Docling today; PaddleOCR-VL/HunyuanOCR on GPU later)
    implements this, so the pipeline never depends on a concrete parser.

    Trade-off: a narrow Protocol keeps backends swappable and testable, at the cost of not
    exposing backend-specific knobs — those belong inside the implementation/config."""

    name: str

    def supports(self, filename: str) -> bool:
        """Whether this backend can handle the given file (by extension)."""
        ...

    def parse(self, file_path: Path, filename: str) -> ParsedDocument:
        """Parse a file on disk into a :class:`ParsedDocument`. Raises :class:`ParsingError`."""
        ...
