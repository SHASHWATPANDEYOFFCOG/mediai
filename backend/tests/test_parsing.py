from __future__ import annotations

import pytest

from app.services.parsing import ParsedTable, get_parser
from app.services.parsing.base import ParsingError
from app.services.parsing.fallback_parser import FallbackParser


def test_fallback_parses_text_file(tmp_path):
    f = tmp_path / "report.txt"
    f.write_text("Hemoglobin: 9.2 g/dL\nSodium: 139 mmol/L\n", encoding="utf-8")
    parser = FallbackParser()
    doc = parser.parse(f, "report.txt")
    assert doc.backend == "fallback"
    assert "Hemoglobin" in doc.full_text
    assert doc.n_chars > 0


def test_fallback_supports_text_and_pdf_not_images():
    parser = FallbackParser()
    assert parser.supports("a.txt") is True
    assert parser.supports("a.pdf") is True
    assert parser.supports("a.png") is False


def test_fallback_rejects_image_with_clear_message(tmp_path):
    f = tmp_path / "scan.png"
    f.write_bytes(b"\x89PNG\r\n")
    with pytest.raises(ParsingError, match="OCR"):
        FallbackParser().parse(f, "scan.png")


def test_get_parser_returns_something_usable():
    # 'auto' returns Docling if installed else fallback; either satisfies the Protocol.
    parser = get_parser()
    assert hasattr(parser, "parse")
    assert hasattr(parser, "supports")


def test_parsed_table_renders_pipe_delimited_text():
    t = ParsedTable(header=["Test", "Result"], rows=[["Sodium", "139"]])
    text = t.to_text()
    assert "Test | Result" in text
    assert "Sodium | 139" in text
