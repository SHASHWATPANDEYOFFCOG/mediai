"""Internal RAG data model (the API contract lives in app.schemas.rag)."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Chunk:
    id: str
    title: str
    text: str
    source: str
    source_type: str
    date: str  # corpus snapshot date (provenance for citations)
    section: str | None = None
    url: str | None = None

    @property
    def searchable(self) -> str:
        """Text used for indexing/retrieval — title carries strong signal, so include it."""
        return f"{self.title}. {self.text}"


@dataclass
class RetrievedChunk:
    chunk: Chunk
    score: float
    dense_rank: int | None = None
    sparse_rank: int | None = None
