"""RAG orchestration: build the hybrid index once, then answer grounded, cited questions.

Provider/stack selection lives here so the API stays declarative. On CPU (defaults) this is:
hashing dense + BM25 sparse → RRF → lexical rerank → extractive cited answer. Swap in MedCPT /
Qdrant / cross-encoder / MedGemma via settings without touching callers.
"""

from __future__ import annotations

from datetime import UTC, datetime
from functools import lru_cache

from app.config import Settings, get_settings
from app.core.disclaimer import RAG_DISCLAIMER
from app.schemas.rag import Citation, RagAnswer, RagStatus
from app.services.rag.answerer import (
    Answerer,
    ExtractiveAnswerer,
    RagError,
    VllmAnswerer,
)
from app.services.rag.corpus import corpus_version, get_corpus
from app.services.rag.embedders import Embedder, HashingEmbedder, MedCptEmbedder
from app.services.rag.rerank import CrossEncoderReranker, LexicalReranker, Reranker
from app.services.rag.retriever import HybridRetriever
from app.services.rag.sparse import BM25Index
from app.services.rag.vectorstore import InMemoryVectorStore, QdrantVectorStore, VectorStore

_SNIPPET_LEN = 260


def get_embedder(settings: Settings) -> Embedder:
    if settings.rag_embedder == "medcpt":
        return MedCptEmbedder()
    return HashingEmbedder()  # auto/hashing → CPU default


def get_reranker(settings: Settings) -> Reranker:
    if settings.rag_embedder == "medcpt" and CrossEncoderReranker.is_available():
        return CrossEncoderReranker()
    return LexicalReranker()


def get_store(settings: Settings, dim: int) -> VectorStore:
    if settings.rag_store == "qdrant" and settings.qdrant_url:
        return QdrantVectorStore(url=settings.qdrant_url, dim=dim)
    return InMemoryVectorStore()


def get_answerer(settings: Settings) -> Answerer:
    if settings.rag_generator == "vllm":
        return VllmAnswerer(settings)
    return ExtractiveAnswerer()  # auto/extractive → CPU default


class RagService:
    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()
        self.corpus = get_corpus()
        self.corpus_version = corpus_version(self.corpus)

        self.embedder = get_embedder(self.settings)
        self.store = get_store(self.settings, dim=getattr(self.embedder, "dim", 512))
        self.reranker = get_reranker(self.settings)
        self.answerer = get_answerer(self.settings)

        ids = [c.id for c in self.corpus]
        docs = [c.searchable for c in self.corpus]
        self.store.upsert(ids, self.embedder.embed_documents(docs))
        self.bm25 = BM25Index(ids, docs)
        self.retriever = HybridRetriever(
            self.corpus, self.embedder, self.store, self.reranker, self.bm25, self.settings
        )

    def answer(self, question: str, expand_terms: list[str] | None = None) -> RagAnswer:
        expand_terms = expand_terms or []
        retrieved = self.retriever.retrieve(question, expand_terms)

        notes: list[str] = []
        # Answer-confidence gate: if the best match is only weakly relevant, abstain rather than
        # answer from a tangential chunk (guards the lexical CPU stack against off-topic questions).
        if retrieved and retrieved[0].score < self.settings.rag_min_answer_score:
            notes.append(
                f"top relevance {retrieved[0].score:.2f} < {self.settings.rag_min_answer_score} "
                "→ treated as insufficient evidence"
            )
            retrieved = []
        generator = self.answerer.name
        try:
            out = self.answerer.answer(question, retrieved)
        except RagError as exc:
            notes.append(f"Answerer '{self.answerer.name}' unavailable ({exc}); used extractive.")
            out = ExtractiveAnswerer().answer(question, retrieved)
            generator = "extractive"

        citations = [
            Citation(
                chunk_id=rc.chunk.id,
                title=rc.chunk.title,
                source=rc.chunk.source,
                source_type=rc.chunk.source_type,
                date=rc.chunk.date,
                section=rc.chunk.section,
                url=rc.chunk.url,
                snippet=_snippet(rc.chunk.text),
                score=rc.score,
            )
            for rc in out.citations
        ]

        return RagAnswer(
            question=question,
            answer=out.answer,
            abstained=out.insufficient_evidence,
            insufficient_evidence=out.insufficient_evidence,
            citations=citations,
            faithfulness=out.faithfulness,
            retriever="dense+bm25+rrf" + ("+rerank" if self.settings.rag_rerank else ""),
            embedder=self.embedder.name,
            generator=generator,
            query_terms=[t for t in expand_terms if t.strip()],
            generated_at=datetime.now(UTC),
            notes=notes + out.notes,
            disclaimer=RAG_DISCLAIMER,
        )

    def status(self) -> RagStatus:
        return RagStatus(
            corpus_version=self.corpus_version,
            n_chunks=len(self.corpus),
            embedder=self.embedder.name,
            generator=self.answerer.name,
            store=getattr(self.store, "name", "memory"),
            rerank=self.settings.rag_rerank,
        )


def _snippet(text: str) -> str:
    return text if len(text) <= _SNIPPET_LEN else text[:_SNIPPET_LEN].rsplit(" ", 1)[0] + "…"


@lru_cache
def get_rag_service() -> RagService:
    return RagService()
