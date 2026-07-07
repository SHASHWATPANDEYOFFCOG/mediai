# Contributing to MediAI

Thanks for your interest in improving MediAI! This project is a **non-diagnostic clinical decision
support** prototype — safety, transparency, and honesty about uncertainty come before features.
Please read this guide and our [Code of Conduct](CODE_OF_CONDUCT.md) before contributing.

> ⚠️ **Medical-safety rule:** never introduce anything that presents output as a diagnosis, removes a
> disclaimer, or hardcodes clinical thresholds in code. Reference ranges and rules live in the YAML
> data files — change medicine there, with a `source`, not in Python.

---

## Ways to contribute

- 🐛 **Report a bug** — open an issue with the Bug Report template.
- 💡 **Request a feature** — open an issue with the Feature Request template.
- 📖 **Improve docs** — READMEs, `docs/architecture.md`, `MODEL_CHOICES.md`.
- 🧪 **Add tests or eval cases** — extraction precision/recall, RAG faithfulness, reasoning rules.
- 🔧 **Fix or build** — pick an open issue and comment before starting larger work.

---

## Development setup

**Backend (Python 3.11+):**

```bash
cd backend
python -m venv .venv
# Windows:  .venv\Scripts\activate   |   macOS/Linux:  source .venv/bin/activate
pip install -e ".[dev]"
uvicorn app.main:app --reload --port 8000     # http://localhost:8000/docs
```

**Frontend (Next.js 14):**

```bash
cd frontend
npm install
npm run dev                                    # http://localhost:3000
```

See the [README](README.md) for the Docker Compose and GPU-profile setups.

---

## Before you open a PR

Run the full local check — CI runs the same commands and must pass:

**Backend**
```bash
cd backend
ruff check .          # lint
ruff format --check . # formatting
mypy app              # types
pytest -q             # tests (no model downloads required)
```

**Frontend**
```bash
cd frontend
npm run lint
npm run build
```

---

## Commit convention — [Conventional Commits](https://www.conventionalcommits.org/)

Format: `type(optional-scope): short imperative summary`

| Type | Use for |
|------|---------|
| `feat` | a new feature |
| `fix` | a bug fix |
| `docs` | documentation only |
| `test` | adding/adjusting tests |
| `refactor` | code change that neither fixes a bug nor adds a feature |
| `perf` | performance improvement |
| `chore` | build, deps, tooling, config |
| `ci` | CI/workflow changes |

Examples:
```
feat(rag): add cross-encoder rerank behind MEDIAI_RAG_RERANKER flag
fix(extraction): normalize mmol/L → mg/dL for glucose
docs(readme): document the gpu compose profile
```

---

## Pull request process

1. **Fork** and branch from `main`: `git checkout -b feat/short-description`.
2. Keep PRs focused — one logical change per PR.
3. Add or update **tests** for behavior changes; update **docs** if you change the API or data files.
4. Ensure all local checks above pass.
5. Fill out the **PR template** completely, including the safety checklist.
6. Link the issue your PR closes (`Closes #123`).

A maintainer will review, may request changes, and will squash-merge once CI is green.

---

## Reporting security issues

**Do not open a public issue for security vulnerabilities.** Email
**Shashwatpandeyoffcog3039@gmail.com** with details and we'll coordinate a fix and disclosure.

Thank you for helping make MediAI safer and better! 🩺
