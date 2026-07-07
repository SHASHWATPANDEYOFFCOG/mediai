# MediAI — Architecture & Phase Roadmap

## 1. Principles

1. **Decision support, not diagnosis.** Safety, uncertainty, and a disclaimer are structural, not
   cosmetic — enforced in the schema (`Flag.unknown` abstention) and the layout (always-on banner).
2. **Deterministic where possible.** Phase 1 uses rules for numeric extraction and flagging: safer,
   testable, cheaper, auditable. Models are added only where they earn their keep, behind interfaces.
3. **Medical behavior lives in DATA.** Reference ranges / LOINC / unit conversions are a YAML file,
   versioned and cited — editing it changes behavior without touching code.
4. **No PHI to third-party APIs.** All Phase-1 processing is local; de-ID runs on ingest.
5. **Modular monolith now, microservices later.** Clean service boundaries; GPU work isolatable.

## 2. Phase-1 request flow

```
Browser (Next.js)
  │  POST /auth/token  → short-lived JWT (RBAC role)
  │  POST /reports/upload  (multipart: file + optional age/sex, Bearer JWT)
  ▼
FastAPI (app/main.py)
  │  api/routes/reports.py  → save temp file, enforce size limit
  ▼
services/pipeline.py
  ├─ parsing/     get_parser() → Docling | FallbackParser   → ParsedDocument (text + tables)
  ├─ deid/        deidentify() → redacted copy + PHI signal (privacy; extraction uses original)
  └─ extraction/  LabExtractor.extract()
        ├─ line parse (table rows + free text)  → (label, value, unit) candidates
        ├─ match_analyte() against synonyms      → keep only known analytes  [safety filter]
        ├─ units.convert_to_canonical()          → normalized value + canonical unit
        └─ reference_ranges.flag()               → age/sex band → flag + delta + band position
  ▼
build_report_result() → ReportResult (results[], roll-ups, disclaimer)  → store  → JSON
  ▼
Browser  GET /reports/{id}  → dashboard: cards + reference-range bars + deltas + disclaimer
```

## 3. Component boundaries (and their upgrade seams)

| Service | Phase 1 impl | Interface (the seam) | Documented upgrade |
|---|---|---|---|
| Parsing | Docling / FallbackParser | `parsing/base.py::DocumentParser` (Protocol) | PaddleOCR-VL / HunyuanOCR on GPU |
| Extraction | regex + synonym table | `extraction/extractor.py::LabExtractor` | PubMedBERT/ClinicalBERT NER + scispaCy |
| Reference ranges | YAML data + resolver | `reference_ranges.yaml` (data) | clinically-validated range sets |
| De-ID | regex (+ optional Presidio) | `deid/deidentify()` | Presidio NER, always-on |
| Reasoning | rules engine (CPU) | `reasoning/base.py::ReasoningProvider` | MedGemma 1.5 via vLLM (wired) |
| RAG embed | hashing (CPU) | `rag/embedders.py::Embedder` | MedCPT dual-encoder (wired) |
| RAG store | in-memory cosine | `rag/vectorstore.py::VectorStore` | Qdrant (wired) |
| RAG rerank | lexical (CPU) | `rag/rerank.py::Reranker` | MedCPT cross-encoder (wired) |
| RAG answer | extractive+cite (CPU) | `rag/answerer.py::Answerer` | MedGemma via vLLM (wired) |
| Trends | distance-vs-band (CPU) | `trends/service.py::TrendsService` | (deterministic; no model needed) |
| Assistant | rule router (CPU) | `assistant/service.py::AssistantService` | MedGemma function-calling (wired) |
| Imaging | quality+abstain (CPU) | `imaging/base.py::ImageClassifier` | MedSigLIP + Grad-CAM (wired) |
| Interop | FHIR R4 / HL7 v2 | `services/interop/` | full profiles / MLLP (extend) |
| Storage | in-memory repo | `store/repository.py::ReportRepository` | Postgres + append-only audit |

Each row is a place where a stronger component drops in **without changing callers** — that's the
whole point of the modular-monolith shape.

## 4. Why these trade-offs (one line each)

- **Docling default (not a VLM parser):** runs on CPU + Apache-2.0; give up a few OmniDocBench points
  vs GPU VLMs. See `MODEL_CHOICES.md`.
- **Rules over LLM for numeric extraction:** determinism + testability; give up recall on messy prose
  (recovered later by an NER layer).
- **In-memory store:** zero-setup demo; give up persistence/scale (Postgres seam is ready).
- **JWT stub with demo creds:** runnable with no IdP; obviously not production auth (loudly labeled).
- **Widen ranges when sex unknown:** fewer false abnormals; give up sensitivity (flagged as lower
  confidence + a note).

## 5. Safety mechanisms already in place (Phase 1)

- `Flag.unknown` abstention when no range fits the patient context — never a bare label.
- Per-result `confidence` (reduced for assumed age/sex, unrecognized units) + human-readable `notes`.
- `source_text` snippet retained per value for traceability.
- Disclaimer returned by the API on every `ReportResult` and rendered on every UI surface.
- De-identification on ingest; original text is not persisted (redacted copy is the retained artifact).
- JWT + RBAC (`patient` < `clinician` < `admin`), upload size limits, CORS allow-list.

## 6. Phase roadmap

- **Phase 2 — Reasoning. ✅ IMPLEMENTED.** Flagged labs → differentials with calibrated confidence,
  explicit abstention, and dual patient/clinician summaries via `GET /reports/{id}/reasoning`.
  Providers behind one interface: a transparent **rule engine (CPU default)** over
  `reasoning_rules.yaml`, and **MedGemma 1.5 4B-it via vLLM** (opt-in, `gpu` profile). Temperature
  calibration (`training/calibrate_temperature.py`) and a QLoRA fine-tune scaffold
  (`training/lora_finetune.py`) are included. Model-reported values are never trusted — evidence is
  re-attached from our extracted data. Full literature citations arrive with Phase 3.

  Reasoning request flow:
  ```
  GET /reports/{id}/reasoning
    → repo.get_reasoning (cache hit? return)
    → ReasoningService.analyze(report)
        ├─ abstain if no results / no abnormal findings
        ├─ get_provider(settings) → Heuristic (CPU) | Vllm (GPU, falls back on error)
        │     Heuristic: RuleEngine over reasoning_rules.yaml → differentials + evidence
        │     Vllm: build_messages → MedGemma → parse JSON → re-attach our evidence values
        ├─ Calibrator(temperature) applied to each confidence
        └─ assemble ReasoningResult (urgent flags, dual summaries, disclaimer) → cache
  ```
- **Phase 3 — Medical RAG. ✅ IMPLEMENTED.** Grounded, cited Q&A via `POST /rag/query`
  (+`GET /rag/status`). Hybrid retrieval: dense (**hashing** CPU default / **MedCPT** wired) + **BM25**
  sparse → **RRF(k=60)** → rerank (**lexical** / **cross-encoder** wired) → **evidence filter** +
  answer-confidence gate. Query is reformulated with the report's abnormal analytes for follow-up
  ("explain my results"). Answers come **only** from retrieved context — **extractive+cited** (CPU,
  faithful by construction) or **MedGemma via vLLM** (wired) — or return **insufficient evidence**.
  Every answer carries citations (chunk id, source, snapshot date, url) + a faithfulness score.
  Corpus is a dated, original demo knowledge base; RAGAS-style eval in `backend/eval/rag_eval.py`.

  RAG request flow:
  ```
  POST /rag/query {question, report_id?}
    → (report_id) expand query with the report's abnormal analytes   [reformulation]
    → HybridRetriever: dense + BM25 → RRF(k=60) → rerank → evidence filter
    → answer-confidence gate (abstain if top score < threshold)
    → Answerer (extractive cites sentences | vLLM answers from context, faithfulness-checked)
    → RagAnswer (answer, citations[with dates], faithfulness, abstained, disclaimer)
  ```
- **Phase 4 — Clinical assistant. ✅ IMPLEMENTED.** Reports grouped by `patient_id`; per-analyte
  **longitudinal trends** with direction judged against the normal band (`GET /patients/{id}/trends`);
  an **agentic assistant** (`POST /assistant/ask`) that classifies intent and routes to tools over
  Phases 1–3 (summary, reasoning, trends, knowledge RAG, reference ranges) with a transparent tool
  trace. Deterministic CPU router by default; MedGemma function-calling is the wired upgrade.
- **Phase 5 — Multimodal. ✅ IMPLEMENTED (CPU-honest).** `POST /images/analyze` computes
  non-diagnostic image-quality metrics and **abstains** from diagnosis on CPU; **MedSigLIP**
  zero-shot classification + **Grad-CAM** are wired for GPU (`MEDIAI_IMAGING_BACKEND=medsiglip`).
  Image results **fuse** with the report's lab reasoning into a joint summary. True pixel-level
  radiology interpretation is inherently the GPU path — MediAI says so rather than faking it.
- **Phase 6 — Platform. ✅ IMPLEMENTED.** Multi-tenant JWTs; **append-only audit log**
  (`/admin/audit`); **right-to-erasure** (`DELETE /patients/{id}`, `DELETE /reports/{id}`);
  per-client **rate limiting**; **security headers**; Prometheus **`/metrics`**; **FHIR R4** +
  **HL7 v2 ORU** export. IaC in `deploy/`: K8s manifests (API/web/datastores, **HPA**, **GPU node
  pool** for vLLM, TLS ingress) + a **Terraform** EKS skeleton with a scale-to-zero GPU node group.

## 7. Scaling note

CPU-bound work (API, parsing, extraction) and GPU-bound work (Phase 2+ inference via vLLM) are
separate processes so they scale independently. The `gpu` docker-compose profile keeps the GPU
server out of the default CPU-only path, which is why the whole Phase-1 stack runs on a laptop.
