# MODEL_CHOICES.md

Every model/architecture decision, recorded so it's auditable and easy to revisit. Phases 1–3 run
on a **CPU-only laptop** with deterministic defaults (Docling parse; rule-based extract/flag; a
rule-engine reasoner; a hashing+BM25 extractive RAG stack). The heavier models — MedGemma
(reasoning + RAG generation), MedCPT + cross-encoder (retrieval) — are **wired behind interfaces**
and activate on a GPU via env flags / the `gpu` compose profile. Each entry says what is ACTIVE vs
WIRED so the choice is deliberate and the upgrade path is explicit.

> ⚠️ The landscape moves monthly. Re-check Papers With Code, Hugging Face trending/medical, and
> CVPR-MIA before locking any choice. Dates below are when last verified.

---

## Parsing / OCR  — **ACTIVE (Phase 1)**
- **Model + version/date:** Docling (IBM / opendatalab lineage), v2.x, used 2026-07.
- **Why chosen:** Apache-2.0, CPU-friendly, robust on PDFs + tables + scanned docs (built-in OCR),
  commercial-safe. It is the correct default for a **CPU-only** Phase 1 where we cannot serve a VLM.
- **Benchmark / paper evidence:** OmniDocBench (CVPR 2025, arXiv:2412.07626) is the reference
  rubric. As of 2026-07 the OmniDocBench composite leaders are **VLM parsers**: PaddleOCR-VL
  (~96.3 self-reported), GLM-OCR (~94.6), HunyuanOCR (arXiv:2511.19575, strongest when
  coordinates matter). Those need a GPU; Docling trades a few points of table accuracy for
  running anywhere. (Leaderboard checked via CodeSOTA / instavar OCR SOTA, 2026-07.)
- **License:** Apache-2.0 — permissive. ✅
- **Alternatives considered & why rejected (for Phase 1):**
  - **PaddleOCR-VL (~0.9B) / HunyuanOCR (~1B):** higher OmniDocBench scores but require serving a
    VLM (GPU) — deferred to the GPU upgrade path.
  - **MinerU2.5:** SOTA-tier tables but **AGPL-3.0** (forces source release on distribution) —
    rejected for a would-be-distributable app; only viable if MediAI stays research-only.
  - **Mistral OCR (cloud):** zero-ops but **cannot receive PHI** — only allowed for public/synthetic
    docs, so unsuitable as the default.
  - **Tesseract/PaddleOCR (offline):** kept as the mental fallback; our code's `FallbackParser`
    (text + pypdf, no OCR) fills the "runs with zero deps" niche instead.
- **Single-GPU / CPU feasibility:** ✅ CPU. VLM parsers become attractive once a GPU is available.
- **Date last verified against current SOTA:** 2026-07-05.
- **Upgrade seam in code:** `app/services/parsing/base.py::DocumentParser` (Protocol). Add a
  `PaddleOcrVlParser` implementing it and switch via `MEDIAI_PARSER_BACKEND`.

---

## Extraction / lab-value NER  — **ACTIVE (Phase 1, rule-based)**
- **Model + version/date:** None (deterministic regex + synonym table), 2026-07.
- **Why chosen:** For **numeric lab values + units**, deterministic rules are safer, fully testable,
  cheaper, and auditable than an LLM. We only emit results for labels that match a known analyte —
  the match-to-known-analyte step is the safety filter.
- **Benchmark / paper evidence:** Per-class precision/recall on a labeled set is the right metric
  (see `backend/eval/extraction_eval.py`). No model to benchmark yet.
- **License:** N/A (our code, Apache-2.0).
- **Planned upgrade:** **PubMedBERT** or **ClinicalBERT** NER + **scispaCy** for messy narrative
  text, keeping the deterministic numeric/unit layer. Slots behind `LabExtractor`'s interface.
- **Date last verified:** 2026-07-05.

---

## Reasoning — heuristic baseline  — **ACTIVE (Phase 2, CPU default)**
- **Model + version/date:** None — transparent rule engine over `reasoning_rules.yaml`, 2026-07.
- **Why chosen:** The user's target is a **CPU-only laptop** where MedGemma cannot run. A
  deterministic, data-driven rule engine makes Phase-2 reasoning actually runnable and demonstrable
  today, is fully auditable (every differential lists its trigger labs), and serves as the safe
  fallback + the baseline the LLM must beat. Confidence + abstention are enforced structurally.
- **Benchmark / paper evidence:** N/A (rules). Evaluated by differential precision/recall vs a
  labeled gold set; it must be beaten by the model provider to justify GPU cost.
- **License:** N/A (our code + data, Apache-2.0).
- **Trade-off:** Rules can't generalize beyond encoded patterns (give up coverage/nuance); the
  MedGemma provider (below) adds that when a GPU is present, behind the same interface.
- **Date last verified:** 2026-07-05.

## Reasoning — MedGemma provider  — **WIRED, GPU-gated (Phase 2, opt-in)**
- **Model + version/date:** `google/medgemma-1.5-4b-it`, released **2026-01-13** (Gemma-3-based).
- **Why chosen:** Best open-weight medical model in its size class; multimodal (text+image); runs on
  a single ~16 GB GPU; LoRA/QLoRA-friendly → clean local fine-tune + calibration path.
- **Benchmark / paper evidence:** MedGemma 1.5 Technical Report (arXiv:2604.05081); ~**91% MedQA**
  (vs Med-PaLM 2's 86.5% in 2023), ~81% PubMedQA; adds 3D radiology / WSI / longitudinal support.
  HF model card `google/medgemma-1.5-4b-it`. Checked 2026-07.
- **License:** **Health AI Developer Foundations (HAI-DEF)** — usable but **NOT** Apache/MIT.
  ⚠️ Flagged: accept terms on HF; review before any distribution.
- **Framing (mandatory):** MedGemma is a **starting point for downstream development**, not for use
  without validation; its outputs are explicitly **not** intended to directly inform diagnosis or
  patient management. Phase 2 must keep abstention + citations.
- **Alternatives considered:**
  - **Qwen3-VL-4B (Apache-2.0):** stronger general text medical QA, weaker clinical vision — pick by
    task mix; a permissive fallback if HAI-DEF terms are a blocker.
  - **MedGemma 27B (text):** better quality, needs a bigger GPU — the scale-up option.
  - **Lingshu-32B / Hulu-Med-32B / MedGPT-oss-20B / QoQ-Med-32B, Med42-v2, OpenBioLLM-70B:**
    research-grade / text-only, larger GPU — revisit if compute grows.
  - **MedSigLIP + classification head:** for **structured disease-label** outputs (not free text);
    same family → clean upgrade path.
- **Single-GPU feasibility:** 4B fits ~16 GB (quantized comfortably). CPU-only: not practical →
  Phase 2 is gated behind the `gpu` compose profile.
- **Date last verified:** 2026-07-05.

---

## Retrieval / RAG — hybrid stack — **ACTIVE (Phase 3)**
- **Pattern + version/date:** MedRAG — dense + **BM25** sparse, fused with **Reciprocal Rank
  Fusion (k=60)**, then a re-ranker, over a vector store; answer only from retrieved context.
  2026-07.
- **Why chosen:** Hybrid dense+sparse+RRF+rerank is a robust, well-understood baseline. Two
  techniques the literature says help *more* than swapping retrievers are built in: **query
  reformulation** (expand with the report's abnormal analytes) and **evidence filtering** (+ an
  answer-confidence gate that abstains on weak matches).
- **CPU default (active):** `HashingEmbedder` (deterministic feature-hashing, zero-download) +
  BM25 + `InMemoryVectorStore` + `LexicalReranker` + **`ExtractiveAnswerer`** (quotes cited
  sentences → faithful by construction, always cites, abstains out-of-domain). Runs on the laptop.
- **Benchmark / paper evidence:** MIRAGE / MedRAG literature; RRF (Cormack et al., 2009, k=60).
  Local RAGAS-style eval (`backend/eval/rag_eval.py`): recall@k 1.0, faithfulness 1.0, abstention
  1.0 on the demo gold set.
- **License:** BM25 algorithmic; MedCPT weights research-permissive (verify per artifact). ✅

## Retrieval / RAG — MedCPT + cross-encoder — **WIRED, GPU-optional (Phase 3, opt-in)**
- **Model + version/date:** `ncbi/MedCPT` query+article dual-encoder + `ncbi/MedCPT-Cross-Encoder`
  reranker. Selected via `MEDIAI_RAG_EMBEDDER=medcpt`.
- **Why chosen:** MedCPT remains the most-used biomedical retriever and a strong, proven default;
  the hashing embedder is lexical, so MedCPT adds the real semantic signal when a GPU is available.
- **Alternatives considered:** Qwen3-Embedding-0.6B (strong general embedder); ModernBERT +
  ColBERTv2 two-stage (marginally beats MedCPT on MIRAGE, indexes faster) — benchmark before
  switching. MedGraphRAG (KG-grounded) for evidence chains later.
- **Generator (wired):** MedGemma via vLLM (`VllmAnswerer`), instructed to answer only from context
  or say "insufficient evidence"; a post-hoc faithfulness check gates it, with extractive fallback.
- **Corpus:** ships a small **original educational** demo corpus with dated snapshots + citation
  metadata (`app/data/knowledge/corpus.jsonl`). Swap for PubMed/StatPearls/guideline snapshots via
  `chunking.section_aware_chunks` (respect licensing; keep snapshot dates).
- **Safety contract (enforced):** answer only from retrieved context or return
  "insufficient evidence"; cite chunk IDs + snapshot dates; faithfulness score on every answer.
- **Infra:** Qdrant vector store (`MEDIAI_RAG_STORE=qdrant`, from docker-compose); vLLM generator.
- **Upgrade seams:** `rag/embedders.py::Embedder`, `rag/vectorstore.py::VectorStore`,
  `rag/rerank.py::Reranker`, `rag/answerer.py::Answerer`.
- **Date last verified:** 2026-07-05.

---

## Trends + Assistant (Phase 4)  — **ACTIVE (no model on CPU)**
- **Approach:** deterministic. Trends judge direction by **distance-from-normal-band** over time;
  the assistant is a **rule-based tool router** over Phases 1–3 with a transparent tool trace.
- **Why:** longitudinal math and intent routing don't need an LLM to be correct, and staying
  deterministic keeps them testable and cheap. **MedGemma function-calling** is the wired upgrade
  (same `AssistantService.ask` interface) for free-form multi-step reasoning.
- **License:** N/A (our code). MedGemma path: HAI-DEF (see Reasoning).

## Vision / Multimodal (Phase 5)  — **stub ACTIVE (CPU) / MedSigLIP WIRED (GPU)**
- **CPU default:** no model — compute non-diagnostic image-quality metrics and **abstain**. This is
  the honest behavior; fabricating findings would be unsafe.
- **Model (wired):** **MedSigLIP** (`google/medsiglip-448`) zero-shot image↔text classification +
  **Grad-CAM** saliency. Same family as MedGemma → clean upgrade path; MedGemma 1.5 multimodal can
  read the image directly for richer findings.
- **Why chosen:** MedSigLIP is the medically-tuned SigLIP vision encoder — a strong, permissively
  spirited base for zero-shot/lightweight-head classification without training a model from scratch.
- **License:** HAI-DEF (like MedGemma) — flag before distribution.
- **Framing:** decision support, not diagnosis; requires validation and, ultimately, a radiologist.
- **Upgrade seam:** `imaging/base.py::ImageClassifier`.
- **Date last verified:** 2026-07-05.

## Interop / Compliance (Phase 6)  — **ACTIVE (no model)**
- FHIR R4 + HL7 v2 mapping, audit log, multi-tenant, erasure, rate-limit, metrics, security headers
  — all deterministic code over standard formats. No model involved.

---

## Infrastructure
- **Vector DB:** Qdrant (filters, Rust, easy) — Milvus if we outgrow it; FAISS for embedded.
- **Serving:** vLLM (GPU) / llama.cpp-GGUF (CPU dev); quantize (GGUF/AWQ) for cost.
- **De-identification:** regex layer (always on) + Microsoft **Presidio** (optional) — Phase-1
  hardening so nothing leaves the box un-redacted. Not a HIPAA Safe Harbor guarantee.

---

### Sources checked (2026-07-05)
- OmniDocBench — https://github.com/opendatalab/OmniDocBench ; arXiv:2412.07626
- HunyuanOCR Technical Report — arXiv:2511.19575
- OCR SOTA leaderboards — CodeSOTA (codesota.com/ocr), instavar OCR SOTA (Feb 2026)
- MedGemma 1.5 — HF `google/medgemma-1.5-4b-it` ; Technical Report arXiv:2604.05081 ; Google Research blog
- Medical LLM leaderboard — awesomeagents.ai/leaderboards/medical-llm-leaderboard
