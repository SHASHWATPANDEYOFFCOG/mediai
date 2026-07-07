"""Internal parsing data model (not the API contract — that's in app.schemas).

Kept as plain dataclasses so parser implementations stay dependency-light and easy to construct
in tests.
"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class ParsedTable:
    """A table as a grid of stringified cells. ``header`` is the first row when detectable."""

    rows: list[list[str]] = field(default_factory=list)
    header: list[str] | None = None

    def to_text(self) -> str:
        """Render as pipe-delimited lines so the line-oriented extractor can read table rows."""
        lines = []
        if self.header:
            lines.append(" | ".join(self.header))
        lines.extend(" | ".join(cell for cell in row) for row in self.rows)
        return "\n".join(lines)


@dataclass
class ParsedDocument:
    """Unified output of any parser backend.

    ``full_text`` always includes table content rendered as text, so downstream extraction can
    operate on a single string while still having structured ``tables`` available when useful.
    """

    full_text: str = ""
    markdown: str = ""
    tables: list[ParsedTable] = field(default_factory=list)
    backend: str = "unknown"
    n_pages: int | None = None
    reading_order_confidence: float | None = None
    metadata: dict = field(default_factory=dict)

    @property
    def n_chars(self) -> int:
        return len(self.full_text)

    @property
    def n_tables(self) -> int:
        return len(self.tables)
