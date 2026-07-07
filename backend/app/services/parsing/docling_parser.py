"""Docling parser backend (default when installed).

Docling is Apache-2.0, CPU-friendly, and commercial-safe — the right default for a CPU-only Phase
1. It handles PDFs (incl. scanned via OCR), office docs, and images, and emits Markdown plus
structured tables. See MODEL_CHOICES.md for the benchmark/license rationale and the GPU upgrade
path (PaddleOCR-VL / HunyuanOCR) when higher table accuracy is needed.

Docling is imported lazily so the package installs and tests run without it.
"""

from __future__ import annotations

from pathlib import Path

from app.services.parsing.base import ParsingError
from app.services.parsing.models import ParsedDocument, ParsedTable

# Everything Docling can reasonably handle in this app.
SUPPORTED_EXTS = {
    ".pdf",
    ".txt",
    ".md",
    ".docx",
    ".pptx",
    ".html",
    ".png",
    ".jpg",
    ".jpeg",
    ".tif",
    ".tiff",
    ".bmp",
    ".webp",
}


class DoclingParser:
    name = "docling"

    def __init__(self) -> None:
        self._converter = None  # lazily constructed on first parse

    @staticmethod
    def is_available() -> bool:
        try:
            import docling  # noqa: F401

            return True
        except ImportError:
            return False

    def supports(self, filename: str) -> bool:
        return Path(filename).suffix.lower() in SUPPORTED_EXTS

    def _get_converter(self):
        if self._converter is None:
            try:
                from docling.document_converter import DocumentConverter
            except ImportError as exc:  # pragma: no cover - optional extra
                raise ParsingError(
                    "Docling is not installed. Install the parsing extra "
                    '(`pip install -e ".[parsing]"`) or set MEDIAI_PARSER_BACKEND=fallback.'
                ) from exc
            self._converter = self._build_light_converter(DocumentConverter)
        return self._converter

    @staticmethod
    def _build_light_converter(DocumentConverter):  # pragma: no cover - depends on docling version
        """Configure Docling for low memory so it doesn't `std::bad_alloc` on modest machines.

        We keep OCR on (needed for scanned pages) but drop the heavy table-structure model and lower
        the render scale — MediAI extracts lab values from OCR text lines, so this trades a little
        table fidelity for staying alive. Falls back to defaults if the options API differs.
        """
        try:
            from docling.datamodel.base_models import InputFormat
            from docling.datamodel.pipeline_options import PdfPipelineOptions
            from docling.document_converter import PdfFormatOption

            opts = PdfPipelineOptions()
            opts.do_ocr = True
            # Keep table structure ON — lab reports are tables, and without it OCR text comes out
            # column-jumbled and no lab values can be read. Save memory elsewhere instead.
            opts.do_table_structure = True
            opts.generate_page_images = False
            # Lower render scale ⇒ smaller image tensors ⇒ much less memory.
            for attr in ("images_scale", "ocr_scale"):
                if hasattr(opts, attr):
                    setattr(opts, attr, 1.0)
            return DocumentConverter(
                format_options={InputFormat.PDF: PdfFormatOption(pipeline_options=opts)}
            )
        except Exception:
            return DocumentConverter()

    def parse(self, file_path: Path, filename: str) -> ParsedDocument:  # pragma: no cover
        # Not covered by unit tests (would download models); exercised via the eval harness.
        converter = self._get_converter()
        try:
            result = converter.convert(str(file_path))
        except Exception as exc:
            raise ParsingError(f"Docling failed to parse {filename}: {exc}") from exc

        doc = result.document
        markdown = doc.export_to_markdown()

        tables: list[ParsedTable] = []
        for table in getattr(doc, "tables", []) or []:
            grid = self._table_to_grid(table)
            if grid:
                header = grid[0] if len(grid) > 1 else None
                body = grid[1:] if header else grid
                tables.append(ParsedTable(rows=body, header=header))

        table_text = "\n\n".join(t.to_text() for t in tables)
        full_text = markdown if not table_text else f"{markdown}\n\n{table_text}"

        return ParsedDocument(
            full_text=full_text,
            markdown=markdown,
            tables=tables,
            backend=self.name,
            n_pages=self._page_count(doc),
            reading_order_confidence=None,
            metadata={"docling": True},
        )

    @staticmethod
    def _page_count(doc) -> int | None:  # pragma: no cover
        """`num_pages` is a method in some Docling versions and an attribute in others."""
        n = getattr(doc, "num_pages", None)
        try:
            return n() if callable(n) else n
        except Exception:
            return None

    @staticmethod
    def _table_to_grid(table) -> list[list[str]]:  # pragma: no cover
        """Best-effort conversion of a Docling table to a list-of-rows grid across versions."""
        # Newer Docling exposes a pandas export.
        for attr in ("export_to_dataframe",):
            fn = getattr(table, attr, None)
            if callable(fn):
                try:
                    df = fn()
                    return [list(map(str, df.columns))] + df.astype(str).values.tolist()
                except Exception:
                    pass
        # Fallback: raw cell data if present.
        data = getattr(table, "data", None)
        if data is not None and hasattr(data, "grid"):
            return [[str(getattr(c, "text", c)) for c in row] for row in data.grid]
        return []
