"""Dense embedders behind one interface.

- HashingEmbedder (default): deterministic feature-hashing bag-of-words, CPU, zero-download. Good
  enough to make dense retrieval functional and testable; it is lexical, so MedCPT adds the real
  semantic signal when a GPU/model is available.
- MedCptEmbedder: `ncbi/MedCPT` query + article encoders (the proven biomedical retriever). Lazy
  transformers import; CPU-capable but slow, GPU-preferred.
"""

from __future__ import annotations

import hashlib
import math
from typing import Protocol, runtime_checkable

from app.services.rag.text import tokenize


@runtime_checkable
class Embedder(Protocol):
    name: str
    dim: int

    def embed_documents(self, texts: list[str]) -> list[list[float]]: ...
    def embed_query(self, text: str) -> list[float]: ...


def _stable_hash(token: str) -> int:
    return int.from_bytes(hashlib.blake2b(token.encode(), digest_size=8).digest(), "big")


class HashingEmbedder:
    name = "hashing"

    def __init__(self, dim: int = 512) -> None:
        self.dim = dim

    def _embed(self, text: str) -> list[float]:
        vec = [0.0] * self.dim
        for tok in tokenize(text):
            h = _stable_hash(tok)
            idx = h % self.dim
            sign = 1.0 if (h >> 63) & 1 else -1.0
            vec[idx] += sign
        norm = math.sqrt(sum(v * v for v in vec)) or 1.0
        return [v / norm for v in vec]

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return [self._embed(t) for t in texts]

    def embed_query(self, text: str) -> list[float]:
        return self._embed(text)


class MedCptEmbedder:  # pragma: no cover - requires model download + torch
    """MedCPT dual-encoder. Not exercised by unit tests (would download ~hundreds of MB)."""

    name = "medcpt"

    def __init__(self) -> None:
        self.dim = 768
        self._q = None
        self._a = None
        self._tok = None

    @staticmethod
    def is_available() -> bool:
        try:
            import torch  # noqa: F401
            import transformers  # noqa: F401

            return True
        except ImportError:
            return False

    def _load(self):
        if self._q is None:
            from transformers import AutoModel, AutoTokenizer

            self._tok = AutoTokenizer.from_pretrained("ncbi/MedCPT-Query-Encoder")
            self._q = AutoModel.from_pretrained("ncbi/MedCPT-Query-Encoder").eval()
            self._a = AutoModel.from_pretrained("ncbi/MedCPT-Article-Encoder").eval()

    def _encode(self, texts: list[str], model) -> list[list[float]]:
        import torch

        self._load()
        with torch.no_grad():
            enc = self._tok(
                texts, truncation=True, padding=True, return_tensors="pt", max_length=512
            )
            out = model(**enc).last_hidden_state[:, 0, :]  # CLS pooling (MedCPT convention)
            return out.cpu().tolist()

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        self._load()
        return self._encode(texts, self._a)

    def embed_query(self, text: str) -> list[float]:
        self._load()
        return self._encode([text], self._q)[0]
