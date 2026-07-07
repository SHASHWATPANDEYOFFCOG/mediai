"""Load the knowledge corpus (JSONL) into Chunk objects.

Each line carries citation metadata including a snapshot `date`, so every retrieved chunk can be
cited with provenance. A real deployment swaps this file for dated PubMed/StatPearls/guideline
snapshots ingested via `chunking.section_aware_chunks`.
"""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

from app.config import KNOWLEDGE_CORPUS_PATH
from app.services.rag.models import Chunk


def load_corpus(path: Path | None = None) -> list[Chunk]:
    path = path or KNOWLEDGE_CORPUS_PATH
    chunks: list[Chunk] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        row = json.loads(line)
        chunks.append(
            Chunk(
                id=row["id"],
                title=row["title"],
                text=row["text"],
                source=row.get("source", "unknown"),
                source_type=row.get("source_type", "unknown"),
                date=str(row.get("date", "unknown")),
                section=row.get("section"),
                url=row.get("url"),
            )
        )
    return chunks


def corpus_version(chunks: list[Chunk]) -> str:
    """Latest snapshot date in the corpus — a coarse but useful version marker."""
    dates = [c.date for c in chunks if c.date and c.date != "unknown"]
    return max(dates) if dates else "unknown"


@lru_cache
def get_corpus() -> list[Chunk]:
    return load_corpus()
