from __future__ import annotations

from app.config import Settings, get_settings
from app.services.parsing.base import DocumentParser
from app.services.parsing.docling_parser import DoclingParser
from app.services.parsing.fallback_parser import FallbackParser
from app.services.parsing.hybrid_parser import HybridParser


def get_parser(settings: Settings | None = None) -> DocumentParser:
    """Select a parser backend from settings.

    - ``fallback`` → dependency-light text/PDF parser only (no OCR)
    - ``docling``  → force Docling for everything (errors clearly if not installed)
    - ``auto``     → Hybrid (pypdf for text PDFs, Docling for images/scanned) when Docling is
      installed; otherwise the fallback parser

    Trade-off: 'auto' keeps ordinary text PDFs off Docling's heavy models (memory-safe) while still
    OCR-ing images and scanned PDFs when needed."""
    settings = settings or get_settings()
    backend = settings.parser_backend.lower()

    if backend == "fallback":
        return FallbackParser()
    if backend == "docling":
        return DoclingParser()
    # auto
    if DoclingParser.is_available():
        return HybridParser()
    return FallbackParser()
