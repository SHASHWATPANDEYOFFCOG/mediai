<div align="center">

# 🩺 MediAI — Clinical Decision Support System

**Parse a patient report → extract structured labs → flag abnormals → reason, cite, and explain — CPU-first, GPU-ready.**

[![CI](https://github.com/SHASHWATPANDEYOFFCOG/mediai/actions/workflows/ci.yml/badge.svg)](https://github.com/SHASHWATPANDEYOFFCOG/mediai/actions/workflows/ci.yml)
[![License: Apache 2.0](https://img.shields.io/badge/License-Apache%202.0-blue.svg)](LICENSE)
[![Version](https://img.shields.io/badge/version-1.0.0-informational.svg)](https://github.com/SHASHWATPANDEYOFFCOG/mediai/releases)
[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-3776AB.svg?logo=python&logoColor=white)](backend/pyproject.toml)
[![Next.js 14](https://img.shields.io/badge/Next.js-14-000000.svg?logo=next.js&logoColor=white)](frontend/package.json)
[![PRs Welcome](https://img.shields.io/badge/PRs-welcome-brightgreen.svg)](CONTRIBUTING.md)

</div>

> **⚠️ DECISION SUPPORT, NOT DIAGNOSIS.** MediAI is a research/portfolio prototype built on
> **synthetic and de-identified data**. It is **not** an FDA-cleared medical device and must not be
> used for real clinical diagnosis or patient management. Every output carries uncertainty,
> evidence, and a disclaimer by design.

MediAI parses a patient report (lab PDF, discharge summary, radiology text, or a scanned image of
one), extracts structured lab values with normalized units and LOINC codes, and flags abnormal
results against **age/sex-adjusted reference ranges stored as data** — then renders each value
against its normal band with a clear delta.

This repository implements **all six phases** end-to-end, CPU-first, with every GPU model wired
behind an interface that activates via an env flag / the `gpu` compose profile.

> **Phase status:** 1 Parse→Flag ✅ · 2 Reasoning ✅ · 3 RAG ✅ · 4 Assistant+Trends ✅ ·
> 5 Multimodal ✅ (CPU-honest: abstains without a GPU vision model) · 6 Platform ✅
> (audit, multi-tenant, erasure, rate-limit, metrics, FHIR/HL7, K8s + Terraform).

---

## ✨ Features

- **Deterministic parse → flag pipeline** — Docling document parsing, rule-based lab extraction, unit normalization, LOINC mapping, and abnormal flagging against age/sex-adjusted ranges. No model required.
- **Reference ranges are DATA, not code** — clinical behavior lives in versioned YAML with a `source` per range; change medicine without changing logic.
- **Clinical reasoning (Phase 2)** — flagged labs → differentials with calibrated confidence, urgency, and honest **abstention**; transparent rule engine on CPU, MedGemma via vLLM on GPU.
- **Grounded, cited RAG (Phase 3)** — hybrid retrieval (dense + BM25 + RRF + rerank); answers **only** from cited context or says "insufficient evidence." Faithful by construction.
- **Trends + agentic assistant (Phase 4)** — per-analyte longitudinal series judged vs the normal band, plus a tool-routing assistant with a transparent trace.
- **Multimodal imaging (Phase 5)** — CPU-honest quality metrics that abstain from diagnosis; MedSigLIP + Grad-CAM wired for GPU.
- **Platform & compliance (Phase 6)** — FHIR R4 / HL7 v2 interop, append-only audit log, right-to-erasure, multi-tenant JWT/RBAC, rate limiting, Prometheus metrics, Kubernetes + Terraform IaC.
- **Safety by design** — disclaimer on every result surface, uncertainty + abstention everywhere, no PHI to third-party APIs.

---

## 🧱 Tech stack

| Layer | Technologies |
|-------|--------------|
| **Frontend** | Next.js 14 (App Router), TypeScript, Tailwind CSS |
| **Backend / API** | Python 3.11+, FastAPI, Pydantic v2, JWT/RBAC, rate-limiting, Prometheus metrics |
| **AI / ML** | Docling (parsing), transparent rule engine ⇄ MedGemma 1.5 via vLLM (GPU), hybrid RAG (dense + BM25 + RRF + rerank), MedCPT / cross-encoder, MedSigLIP, Presidio de-ID |
| **Data stores** | PostgreSQL 16 · Redis 7 · Qdrant (vectors) · MinIO (S3-compatible object store) |
| **Infra / DevOps** | Docker Compose (CPU + `gpu` profile), Kubernetes (HPA, GPU node pool), Terraform (EKS) |
| **Quality** | pytest · ruff · mypy · GitHub Actions CI |

---

## 🗺️ Architecture (modular monolith → microservices later)

```
Frontend (Next.js/TS/Tailwind)
      │  REST + JWT
      ▼
API Gateway (FastAPI + Pydantic + JWT/RBAC + rate-limit)
      │
      ├── Parsing service        services/parsing      (Docling ⇢ swap for PaddleOCR-VL on GPU)
      ├── Extraction service     services/extraction   (NER-ready; regex/rules today)
      ├── De-ID service          services/deid         (Presidio stub — no PHI leaves the box)
      ├── Reasoning service      services/reasoning    (Phase 2 — rules (CPU) | MedGemma via vLLM)
      ├── RAG service            services/rag          (Phase 3 — dense+BM25+RRF+rerank, cited)
      └── Explainability service services/explainability (Phase 3+)                       [stub]

Storage:  PostgreSQL · Redis · Qdrant · object store (MinIO)
Infra:    vLLM GPU server (optional profile) · Prometheus/Grafana/Loki (later)
```

GPU-bound inference (Phase 2+) is isolated behind the `gpu` compose profile so CPU-bound work
(API/parsing/extraction) scales independently — and so this repo runs on a **CPU-only laptop today**.

---

## 📸 Screenshots & demo

> _Placeholders — drop real assets into `docs/media/` and update the links below._

| Results dashboard | Reasoning & differentials |
|-------------------|---------------------------|
| ![Dashboard placeholder](docs/media/dashboard.png) | ![Reasoning placeholder](docs/media/reasoning.png) |

**Demo:** _add a GIF or Loom/YouTube link here_ → `docs/media/demo.gif`

---

## 🚀 Installation

### Option A — Windows one-command launcher (easiest)

Once set up (see below), just run from the project root — or double-click `run.bat`:

```powershell
.\run.ps1
```

This starts the web app on **http://localhost:3000** and the API on **http://127.0.0.1:8077**
(the backend runs in an **auto-restart loop**, so it self-heals if a heavy OCR job ever crashes it),
then opens your browser. Keep the launcher window open; press **Ctrl+C** to stop.

> The API runs on **8077** (not 8000) because a common Node/Express dev server squats
> `localhost:8000` on IPv6; `frontend/.env.local` points the web app at `http://127.0.0.1:8077`.

### Option B — No Docker (manual, two terminals)

```bash
cd backend
python -m venv .venv
# Windows:  .venv\Scripts\activate
# macOS/Linux:  source .venv/bin/activate
pip install -e ".[dev]"

# Run the API (in-memory store; no external services needed)
uvicorn app.main:app --reload --port 8000
#  → http://localhost:8000/docs  (OpenAPI)

# Run the tests (do NOT require Docling or any model download)
pytest -q
```

In a second terminal:

```bash
cd frontend
npm install
npm run dev
#  → http://localhost:3000
```

Upload `backend/samples/sample_lab_report.txt` (or any lab PDF) and open the results dashboard.

> **Docling note:** the full Docling parser is an optional extra (`pip install -e ".[parsing]"`).
> If Docling is not installed, the service transparently falls back to a plain-text / PDF-text
> parser so the app and tests still run. PDFs need at least `pypdf` (included in `[parsing]`).

### Option C — Docker Compose (full local stack)

```bash
cp .env.example .env      # then edit secrets
docker compose up --build
#  API   → http://localhost:8000
#  Web   → http://localhost:3000
#  Qdrant→ http://localhost:6333/dashboard
#  MinIO → http://localhost:9001
```

The optional GPU inference server (Phase 2) is **not** started by default:

```bash
docker compose --profile gpu up   # requires an NVIDIA GPU + nvidia-container-toolkit
```

---

## 🧪 Usage

### Reference ranges are DATA, not code

Age/sex-adjusted reference ranges, LOINC codes, unit conversions, and analyte synonyms live in
[`backend/app/data/reference_ranges.yaml`](backend/app/data/reference_ranges.yaml). Edit that file
to change medical behavior — no code change, no redeploy of logic. Every range carries a `source`
and the data file carries a snapshot `version` date so results are auditable.

> These demo ranges are compiled from public sources for illustration only. **Do not use them for
> clinical decisions.**

### Phase 2 — clinical reasoning

```bash
# fetch reasoning for a report (computed on first call, then cached)
GET /reports/{id}/reasoning     # → differentials + dual summaries + disclaimer
```

- **CPU default (`heuristic`):** a transparent rule engine over
  [`reasoning_rules.yaml`](backend/app/data/reasoning_rules.yaml). Each rule is DATA and every
  differential lists the exact labs that triggered it.
- **GPU path (`vllm`):** MedGemma 1.5 4B-it via an OpenAI-compatible vLLM server. Turn on with
  `MEDIAI_REASONING_BACKEND=vllm` and `docker compose --profile gpu up`. Falls back to the heuristic
  reasoner if the model server is unreachable.
- **Calibrate confidence** (CPU): `python -m training.calibrate_temperature --demo`.

### Phase 3 — grounded, cited Q&A (medical RAG)

```bash
GET  /rag/status                            # corpus version, chunk count, active backends
POST /rag/query  {question, report_id?}     # → grounded answer + citations + faithfulness
```

Hybrid retrieval (dense + BM25 → RRF k=60 → rerank → evidence filter). CPU default quotes cited
sentences (faithful by construction); GPU path uses MedCPT + cross-encoder over Qdrant + MedGemma
generation. Out-of-domain questions **abstain** rather than guess.

### Phase 4 — trends + agentic assistant

```bash
GET  /patients/{id}/trends                                  # per-analyte series vs the normal band
POST /assistant/ask  {question, report_id?, patient_id?}    # routes to a tool, returns a trace
```

### Phase 5 — multimodal imaging

```bash
POST /images/analyze   (image + modality + report_id?)      # quality metrics; fuses with labs
```

### Phase 6 — interop & compliance

```bash
GET    /reports/{id}/fhir        # FHIR R4 Bundle
GET    /reports/{id}/hl7         # HL7 v2 ORU
GET    /admin/audit              # append-only audit log
DELETE /patients/{id}            # right-to-erasure
GET    /metrics                  # Prometheus
```

See [`docs/architecture.md`](docs/architecture.md) for the full decision log and phase roadmap, and
[`MODEL_CHOICES.md`](MODEL_CHOICES.md) for every model decision with benchmark/paper/license notes.

---

## 📁 Repository layout (anticipates all 6 phases)

```
mediai/
├── README.md
├── MODEL_CHOICES.md            # auditable model decisions (benchmarks, licenses)
├── LICENSE                     # Apache-2.0
├── docker-compose.yml          # API + Postgres + Redis + Qdrant + MinIO (+ gpu profile)
├── .env.example
├── .github/                    # CI workflow, issue & PR templates
├── backend/
│   ├── pyproject.toml
│   ├── app/
│   │   ├── main.py             # FastAPI app + CORS + router wiring
│   │   ├── config.py           # pydantic-settings
│   │   ├── api/routes/         # auth, reports, rag, patients, assistant, imaging, admin
│   │   ├── core/               # security (JWT/RBAC), disclaimer, metrics, rate-limit
│   │   ├── schemas/            # Pydantic models (the API contract)
│   │   ├── services/
│   │   │   ├── parsing/        # Docling behind a Protocol + fallback  ← Phase 1
│   │   │   ├── extraction/     # lab-value extraction + units + LOINC + ranges ← Phase 1
│   │   │   ├── deid/           # PHI de-identification (Presidio stub)
│   │   │   ├── reasoning/      # Phase 2 — rules engine + heuristic/vLLM providers + calibration
│   │   │   ├── rag/            # Phase 3 — embedders/sparse/fusion/rerank/retriever/answerer
│   │   │   ├── trends/         # Phase 4 — longitudinal analyte series
│   │   │   ├── assistant/      # Phase 4 — agentic tool router
│   │   │   ├── imaging/        # Phase 5 — image quality metrics / MedSigLIP seam
│   │   │   ├── interop/        # Phase 6 — FHIR / HL7
│   │   │   └── explainability/ # Phase 3+ stub
│   │   ├── data/
│   │   │   ├── reference_ranges.yaml   # age/sex-adjusted ranges (DATA)  ← Phase 1
│   │   │   ├── reasoning_rules.yaml    # lab→condition rules (DATA)      ← Phase 2
│   │   │   └── knowledge/corpus.jsonl  # cited knowledge base (DATA)     ← Phase 3
│   │   └── store/              # report repository (in-memory now; Postgres seam)
│   ├── eval/                   # parsing + extraction P/R + RAGAS-style RAG eval
│   ├── training/               # Phase 2 MedGemma LoRA + confidence calibration (GPU for training)
│   ├── samples/                # synthetic sample reports
│   └── tests/
├── frontend/                   # Next.js App Router dashboard
├── deploy/                     # Kubernetes manifests + Terraform (EKS)
└── docs/architecture.md
```

---

## 🤝 Contributing

Contributions are welcome! Please read **[CONTRIBUTING.md](CONTRIBUTING.md)** for the dev setup,
coding standards (ruff + mypy + pytest), and PR process, and our
**[Code of Conduct](CODE_OF_CONDUCT.md)**.

1. Fork the repo and create a branch: `git checkout -b feat/your-feature`
2. Make your change; run `ruff check .`, `mypy app`, and `pytest -q` in `backend/`
3. Commit using [Conventional Commits](https://www.conventionalcommits.org/) (`feat:`, `fix:`, …)
4. Open a Pull Request using the template

---

## 📄 License

Licensed under the **Apache License 2.0** — permissive, with an explicit patent grant well suited to
clinical/enterprise adoption. See [LICENSE](LICENSE) for the full text.

---

## 📬 Contact

**Shashwat Kumar Pandey**

- GitHub: [@SHASHWATPANDEYOFFCOG](https://github.com/SHASHWATPANDEYOFFCOG)
- Email: [Shashwatpandeyoffcog3039@gmail.com](mailto:Shashwatpandeyoffcog3039@gmail.com)
- Issues & feature requests: [github.com/SHASHWATPANDEYOFFCOG/mediai/issues](https://github.com/SHASHWATPANDEYOFFCOG/mediai/issues)

---

<div align="center">
<sub>Built with care for safe, transparent, non-diagnostic clinical decision support.</sub>
</div>
