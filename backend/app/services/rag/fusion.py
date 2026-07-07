"""Reciprocal Rank Fusion (RRF) — combine dense and sparse rankings.

RRF is rank-based, so it fuses retrievers with incomparable score scales (cosine vs BM25) without
tuning. Score for a doc = sum over lists of 1/(k + rank), rank 1-indexed. k=60 is the standard
default (Cormack et al., 2009).
"""

from __future__ import annotations


def reciprocal_rank_fusion(ranked_lists: list[list[str]], k: int = 60) -> list[tuple[str, float]]:
    scores: dict[str, float] = {}
    for ranked in ranked_lists:
        for rank, doc_id in enumerate(ranked, start=1):
            scores[doc_id] = scores.get(doc_id, 0.0) + 1.0 / (k + rank)
    fused = sorted(scores.items(), key=lambda x: x[1], reverse=True)
    return fused
