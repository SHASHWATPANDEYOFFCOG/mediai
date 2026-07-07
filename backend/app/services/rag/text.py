"""Shared tokenization for the RAG stack (BM25, hashing embedder, lexical rerank).

Deterministic and dependency-free so retrieval behaves identically in tests and prod. Light
stemming (plural stripping) is enough for a small corpus; a real deployment would use the model
tokenizers (MedCPT / cross-encoder) instead.
"""

from __future__ import annotations

import re

_TOKEN_RE = re.compile(r"[a-z0-9]+")

# Small English + generic stoplist; keep clinically meaningful short tokens out of it.
_STOPWORDS = {
    "a",
    "an",
    "and",
    "are",
    "as",
    "at",
    "be",
    "by",
    "for",
    "from",
    "has",
    "have",
    "in",
    "into",
    "is",
    "it",
    "its",
    "of",
    "on",
    "or",
    "that",
    "the",
    "to",
    "was",
    "were",
    "with",
    "which",
    "this",
    "these",
    "those",
    "can",
    "may",
    "will",
    "would",
    "should",
    "could",
    "than",
    "then",
    "when",
    "what",
    "how",
    "why",
    "does",
    "do",
    "my",
    "i",
    "you",
    "your",
    "about",
    "there",
    "their",
    "them",
    "they",
    "he",
    "she",
    "his",
    "her",
    "we",
    "our",
    "if",
    "but",
    "not",
    "no",
    "so",
    "such",
    "also",
    "more",
    "most",
    "some",
    "any",
    "all",
    "each",
    "other",
}


def tokenize(text: str) -> list[str]:
    tokens = _TOKEN_RE.findall(text.lower())
    return [_stem(t) for t in tokens if t not in _STOPWORDS and len(t) > 1]


def _stem(token: str) -> str:
    # Very light normalization: unify simple plurals so "platelets"/"platelet" match.
    if len(token) > 4 and token.endswith("ies"):
        return token[:-3] + "y"
    if len(token) > 3 and token.endswith("s") and not token.endswith("ss"):
        return token[:-1]
    return token
