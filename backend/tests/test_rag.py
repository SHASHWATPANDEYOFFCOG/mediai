from __future__ import annotations

from app.config import Settings
from app.services.rag import get_rag_service
from app.services.rag.chunking import section_aware_chunks
from app.services.rag.embedders import HashingEmbedder
from app.services.rag.fusion import reciprocal_rank_fusion
from app.services.rag.service import RagService
from app.services.rag.sparse import BM25Index


def test_bm25_ranks_relevant_doc_first():
    idx = BM25Index(
        ["a", "b", "c"],
        [
            "potassium is an electrolyte in the blood",
            "hemoglobin carries oxygen in red blood cells",
            "the liver produces bile",
        ],
    )
    results = idx.search("high potassium electrolyte", top_k=3)
    assert results[0][0] == "a"


def test_rrf_fuses_rankings():
    # 'y' is rank 1 in both lists → unambiguously tops the fusion.
    fused = reciprocal_rank_fusion([["y", "x", "z"], ["y", "x"]], k=60)
    ids = [cid for cid, _ in fused]
    assert ids[0] == "y"
    assert ids[1] == "x"  # rank 2 in both, above z


def test_hashing_embedder_is_deterministic_and_fixed_dim():
    e = HashingEmbedder(dim=128)
    v1 = e.embed_query("low hemoglobin anemia")
    v2 = e.embed_query("low hemoglobin anemia")
    assert v1 == v2
    assert len(v1) == 128


def test_section_aware_chunking_splits_on_headings():
    text = (
        "# Intro\nFirst section body sentence. Another sentence here.\n"
        "# Details\nSecond section body."
    )
    chunks = section_aware_chunks(
        text, doc_id="d1", title="Doc", source="s", source_type="reference", date="2026-01-01"
    )
    assert len(chunks) >= 2
    assert any("Intro" in c.title for c in chunks)
    assert all(c.date == "2026-01-01" for c in chunks)


def test_retriever_finds_relevant_chunk():
    svc = get_rag_service()
    retrieved = svc.retriever.retrieve("What does a low hemoglobin mean?")
    ids = [rc.chunk.id for rc in retrieved]
    assert any(cid in ids for cid in ["anemia-overview", "hemoglobin-reference", "hematocrit"])


def test_answer_is_grounded_and_cited():
    svc = get_rag_service()
    ans = svc.answer("Is a high potassium level dangerous?")
    assert ans.abstained is False
    assert ans.faithfulness == 1.0  # extractive
    assert ans.citations
    top = ans.citations[0]
    assert top.chunk_id == "hyperkalemia"
    assert top.date and top.source  # provenance present
    assert "[1]" in ans.answer


def test_abstains_when_out_of_domain():
    svc = get_rag_service()
    ans = svc.answer("What is the capital of France?")
    assert ans.abstained is True
    assert ans.insufficient_evidence is True
    assert ans.citations == []


def test_followup_expand_terms_are_recorded():
    svc = get_rag_service()
    ans = svc.answer("What do these results mean?", expand_terms=["Hemoglobin", "Potassium"])
    assert "Hemoglobin" in ans.query_terms
    assert "Potassium" in ans.query_terms


def test_vllm_answerer_failure_falls_back_to_extractive():
    settings = Settings(rag_generator="vllm", vllm_url="http://127.0.0.1:1/v1")
    svc = RagService(settings=settings)
    ans = svc.answer("Is a high potassium level dangerous?")
    assert ans.generator == "extractive"
    assert any("unavailable" in n.lower() for n in ans.notes)
    assert ans.citations
