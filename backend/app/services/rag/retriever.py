"""Hybrid retriever: dense + BM25 → RRF fuse → rerank → evidence-filter.

Two techniques the literature shows help more than swapping the base retriever are built in:
  - Query reformulation: the query is expanded with caller-supplied entity terms (e.g. the abnormal
    analytes from a report), improving recall for follow-up questions.
  - Evidence filtering: candidates below a relevance threshold are dropped, so a weak match becomes
    an honest "insufficient evidence" rather than a confident wrong answer.
"""

from __future__ import annotations

from app.config import Settings
from app.services.rag.embedders import Embedder
from app.services.rag.fusion import reciprocal_rank_fusion
from app.services.rag.models import Chunk, RetrievedChunk
from app.services.rag.rerank import Reranker
from app.services.rag.vectorstore import VectorStore


class HybridRetriever:
    def __init__(
        self,
        chunks: list[Chunk],
        embedder: Embedder,
        store: VectorStore,
        reranker: Reranker,
        bm25,
        settings: Settings,
    ) -> None:
        self.chunks = chunks
        self.by_id = {c.id: c for c in chunks}
        self.embedder = embedder
        self.store = store
        self.reranker = reranker
        self.bm25 = bm25
        self.settings = settings

    def reformulate(self, question: str, expand_terms: list[str]) -> str:
        extra = " ".join(dict.fromkeys(t.strip() for t in expand_terms if t.strip()))
        return f"{question} {extra}".strip()

    def retrieve(
        self, question: str, expand_terms: list[str] | None = None
    ) -> list[RetrievedChunk]:
        query = self.reformulate(question, expand_terms or [])
        n = self.settings.rag_candidates

        qvec = self.embedder.embed_query(query)
        dense = self.store.search(qvec, n)
        sparse = self.bm25.search(query, n)

        dense_ids = [cid for cid, _ in dense]
        sparse_ids = [cid for cid, _ in sparse]
        dense_rank = {cid: i + 1 for i, cid in enumerate(dense_ids)}
        sparse_rank = {cid: i + 1 for i, cid in enumerate(sparse_ids)}

        fused = reciprocal_rank_fusion([dense_ids, sparse_ids], k=self.settings.rag_rrf_k)
        candidate_ids = [cid for cid, _ in fused[:n] if cid in self.by_id]
        candidates = [self.by_id[cid] for cid in candidate_ids]
        if not candidates:
            return []

        if self.settings.rag_rerank:
            scored = self.reranker.rerank(query, candidates)
        else:
            m = max(len(candidates), 1)
            scored = [(c, 1.0 - i / m) for i, c in enumerate(candidates)]

        results: list[RetrievedChunk] = []
        for chunk, score in scored:
            if score < self.settings.rag_min_score:
                continue
            results.append(
                RetrievedChunk(
                    chunk=chunk,
                    score=round(float(score), 4),
                    dense_rank=dense_rank.get(chunk.id),
                    sparse_rank=sparse_rank.get(chunk.id),
                )
            )
            if len(results) >= self.settings.rag_top_k:
                break
        return results
