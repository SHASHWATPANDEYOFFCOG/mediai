"""Dependency-light fallback parser.

Handles plain text/markdown always, and text-based PDFs when ``pypdf`` is available. It does NOT
do OCR — scanned images / scanned PDFs require Docling (or a dedicated OCR backend). Keeping a
zero/near-zero-dependency parser means the API and the whole test suite run on a bare CPU laptop
without downloading any models.
"""

from __future__ import annotations

from pathlib import Path

from app.services.parsing.base import ParsingError
from app.services.parsing.models import ParsedDocument

TEXT_EXTS = {".txt", ".md", ".csv", ".text"}
PDF_EXTS = {".pdf"}
IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".tif", ".tiff", ".bmp", ".webp"}


class FallbackParser:
    name = "fallback"

    def supports(self, filename: str) -> bool:
        return Path(filename).suffix.lower() in (TEXT_EXTS | PDF_EXTS)

    def parse(self, file_path: Path, filename: str) -> ParsedDocument:
        ext = Path(filename).suffix.lower()
        if ext in TEXT_EXTS:
            return self._parse_text(file_path)
        if ext in PDF_EXTS:
            return self._parse_pdf(file_path)
        if ext in IMAGE_EXTS:
            raise ParsingError(
                "The fallback parser cannot OCR images. Install the parsing extra "
                '(`pip install -e ".[parsing]"`) to enable the Docling OCR backend.'
            )
        raise ParsingError(f"Unsupported file type: {ext or '(none)'}")

    def _parse_text(self, file_path: Path) -> ParsedDocument:
        text = file_path.read_text(encoding="utf-8", errors="replace")
        return ParsedDocument(
            full_text=text,
            markdown=text,
            backend=self.name,
            n_pages=1,
            reading_order_confidence=1.0,  # plain text is trivially ordered
        )

    def _parse_pdf(self, file_path: Path) -> ParsedDocument:
        try:
            from pypdf import PdfReader
        except ImportError as exc:  # pragma: no cover - depends on optional extra
            raise ParsingError(
                "PDF parsing needs `pypdf`. Install the parsing extra: "
                '`pip install -e ".[parsing]"`.'
            ) from exc

        reader = PdfReader(str(file_path))
        pages = [page.extract_text() or "" for page in reader.pages]
        text = "\n".join(pages)
        if not text.strip():
            raise ParsingError(
                "No extractable text found — this PDF is likely scanned. Use the Docling "
                "backend for OCR."
            )
        return ParsedDocument(
            full_text=text,
            markdown=text,
            backend=self.name,
            n_pages=len(pages),
            reading_order_confidence=None,
        )
