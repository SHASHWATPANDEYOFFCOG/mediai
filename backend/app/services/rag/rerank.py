"""Re-rank fused candidates for precision, and produce a relevance score used to gate evidence.

- LexicalReranker (default): query-term recall + a title bonus, in [0,1]. Deterministic, CPU.
- CrossEncoderReranker: MedCPT cross-encoder (`ncbi/MedCPT-Cross-Encoder`); higher precision, needs
  the model (GPU-preferred). Lazy import.
"""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from app.services.rag.models import Chunk
from app.services.rag.text import tokenize


@runtime_checkable
class Reranker(Protocol):
    name: str

    def rerank(self, query: str, chunks: list[Chunk]) -> list[tuple[Chunk, float]]: ...


class LexicalReranker:
    name = "lexical"

    def rerank(self, query: str, chunks: list[Chunk]) -> list[tuple[Chunk, float]]:
        q = set(tokenize(query))
        scored: list[tuple[Chunk, float]] = []
        for ch in chunks:
            if not q:
                scored.append((ch, 0.0))
                continue
            body = set(tokenize(ch.searchable))
            title = set(tokenize(ch.title))
            recall = len(q & body) / len(q)
            title_bonus = 0.15 * (len(q & title) / len(q))
            scored.append((ch, min(recall + title_bonus, 1.0)))
        scored.sort(key=lambda x: x[1], reverse=True)
        return scored


class CrossEncoderReranker:  # pragma: no cover - requires model download
    name = "cross-encoder"

    def __init__(self, model_name: str = "ncbi/MedCPT-Cross-Encoder") -> None:
        self.model_name = model_name
        self._model = None

    @staticmethod
    def is_available() -> bool:
        try:
            import sentence_transformers  # noqa: F401

            return True
        except ImportError:
            return False

    def _load(self):
        if self._model is None:
            from sentence_transformers import CrossEncoder

            self._model = CrossEncoder(self.model_name)
        return self._model

    def rerank(self, query: str, chunks: list[Chunk]) -> list[tuple[Chunk, float]]:
        import math

        model = self._load()
        pairs = [[query, ch.text] for ch in chunks]
        logits = model.predict(pairs)
        scored = [
            (ch, 1.0 / (1.0 + math.exp(-float(s)))) for ch, s in zip(chunks, logits, strict=False)
        ]
        scored.sort(key=lambda x: x[1], reverse=True)
        return scored
