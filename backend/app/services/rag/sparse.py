"""BM25 sparse retrieval (Okapi BM25), pure Python — the sparse half of hybrid retrieval.

BM25 is a strong, dependency-free lexical baseline and pairs with dense retrieval via RRF. Kept
deterministic for testable behavior.
"""

from __future__ import annotations

import math
from collections import Counter

from app.services.rag.text import tokenize


class BM25Index:
    def __init__(
        self, doc_ids: list[str], docs: list[str], k1: float = 1.5, b: float = 0.75
    ) -> None:
        self.k1 = k1
        self.b = b
        self.doc_ids = doc_ids
        self.doc_tokens = [tokenize(d) for d in docs]
        self.doc_len = [len(t) for t in self.doc_tokens]
        self.avgdl = (sum(self.doc_len) / len(self.doc_len)) if self.doc_len else 0.0
        self.tf: list[Counter] = [Counter(t) for t in self.doc_tokens]

        n = len(docs)
        df: Counter = Counter()
        for toks in self.doc_tokens:
            for term in set(toks):
                df[term] += 1
        # BM25 idf with +1 smoothing (always non-negative).
        self.idf = {
            term: math.log(1 + (n - freq + 0.5) / (freq + 0.5)) for term, freq in df.items()
        }

    def search(self, query: str, top_k: int) -> list[tuple[str, float]]:
        q_terms = tokenize(query)
        scores: list[tuple[str, float]] = []
        for i, doc_id in enumerate(self.doc_ids):
            score = 0.0
            dl = self.doc_len[i] or 1
            for term in q_terms:
                if term not in self.tf[i]:
                    continue
                idf = self.idf.get(term, 0.0)
                freq = self.tf[i][term]
                denom = freq + self.k1 * (1 - self.b + self.b * dl / (self.avgdl or 1))
                score += idf * (freq * (self.k1 + 1)) / denom
            if score > 0:
                scores.append((doc_id, score))
        scores.sort(key=lambda x: x[1], reverse=True)
        return scores[:top_k]
