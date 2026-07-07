"""Section-aware chunking for ingesting raw documents into the corpus.

Splits on markdown-ish headings first (so a chunk stays within one section), then packs sentences
into ~target-token windows with overlap, preserving source metadata on every chunk. The corpus
shipped with MediAI is pre-chunked; this utility is how you'd add PubMed/StatPearls/guideline text.
"""

from __future__ import annotations

import re

from app.services.rag.models import Chunk
from app.services.rag.text import tokenize

_HEADING_RE = re.compile(r"^\s{0,3}#{1,6}\s+(.*)$", re.MULTILINE)
_SENT_RE = re.compile(r"(?<=[.!?])\s+")


def section_aware_chunks(
    text: str,
    *,
    doc_id: str,
    title: str,
    source: str,
    source_type: str,
    date: str,
    url: str | None = None,
    target_tokens: int = 320,
    overlap_tokens: int = 48,
) -> list[Chunk]:
    """Chunk `text` into ~`target_tokens` windows that never cross a section boundary."""
    chunks: list[Chunk] = []
    for sec_idx, (section, body) in enumerate(_split_sections(text)):
        for win_idx, window in enumerate(_pack(body, target_tokens, overlap_tokens)):
            chunks.append(
                Chunk(
                    id=f"{doc_id}::s{sec_idx}::c{win_idx}",
                    title=title if not section else f"{title} — {section}",
                    text=window,
                    source=source,
                    source_type=source_type,
                    date=date,
                    section=section or None,
                    url=url,
                )
            )
    return chunks


def _split_sections(text: str) -> list[tuple[str, str]]:
    headings = list(_HEADING_RE.finditer(text))
    if not headings:
        return [("", text.strip())]
    sections: list[tuple[str, str]] = []
    pre = text[: headings[0].start()].strip()
    if pre:
        sections.append(("", pre))
    for i, h in enumerate(headings):
        start = h.end()
        end = headings[i + 1].start() if i + 1 < len(headings) else len(text)
        sections.append((h.group(1).strip(), text[start:end].strip()))
    return sections


def _pack(body: str, target_tokens: int, overlap_tokens: int) -> list[str]:
    sentences = [s.strip() for s in _SENT_RE.split(body) if s.strip()]
    windows: list[str] = []
    cur: list[str] = []
    cur_len = 0
    for sent in sentences:
        n = len(tokenize(sent))
        if cur and cur_len + n > target_tokens:
            windows.append(" ".join(cur))
            # Start next window with a sentence-level overlap tail.
            cur, cur_len = _overlap_tail(cur, overlap_tokens)
        cur.append(sent)
        cur_len += n
    if cur:
        windows.append(" ".join(cur))
    return windows or ([body] if body else [])


def _overlap_tail(sentences: list[str], overlap_tokens: int) -> tuple[list[str], int]:
    tail: list[str] = []
    total = 0
    for sent in reversed(sentences):
        n = len(tokenize(sent))
        if total + n > overlap_tokens and tail:
            break
        tail.insert(0, sent)
        total += n
    return tail, total
