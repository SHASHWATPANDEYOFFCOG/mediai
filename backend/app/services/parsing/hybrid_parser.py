"""Hybrid parser: use the cheapest backend that can handle each file.

- Text / Markdown → plain read.
- PDF → try **pypdf** first (fast, no models, no OOM). Only if it yields no text — i.e. a scanned
  PDF — fall back to Docling OCR.
- Images / office docs → Docling (with OCR).

This is the key memory fix: ordinary text lab-report PDFs never load Docling's torch models, so they
can't trigger `std::bad_alloc`. Docling is reserved for the cases that actually need OCR.
"""

from __future__ import annotations

from pathlib import Path

from app.services.parsing.base import ParsingError
from app.services.parsing.docling_parser import DoclingParser
from app.services.parsing.fallback_parser import PDF_EXTS, TEXT_EXTS, FallbackParser
from app.services.parsing.models import ParsedDocument


class HybridParser:
    name = "hybrid"

    def __init__(self) -> None:
        self.fallback = FallbackParser()
        self._docling = DoclingParser() if DoclingParser.is_available() else None

    def supports(self, filename: str) -> bool:
        if self.fallback.supports(filename):
            return True
        return bool(self._docling and self._docling.supports(filename))

    def parse(self, file_path: Path, filename: str) -> ParsedDocument:
        ext = Path(filename).suffix.lower()

        if ext in TEXT_EXTS:
            return self.fallback.parse(file_path, filename)

        if ext in PDF_EXTS:
            # 1) Cheap path: extract embedded text with pypdf.
            try:
                doc = self.fallback.parse(file_path, filename)
                if doc.full_text.strip():
                    return doc
            except ParsingError:
                pass  # no extractable text → treat as scanned below
            # 2) Scanned PDF → Docling OCR (heavier).
            if self._docling is not None:
                return self._docling.parse(file_path, filename)
            raise ParsingError(
                "This PDF has no embedded text (looks scanned) and the OCR backend is unavailable."
            )

        # Images / office formats → Docling.
        if self._docling is not None:
            return self._docling.parse(file_path, filename)
        return self.fallback.parse(file_path, filename)  # raises a clear error for images
