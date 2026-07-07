<!-- Thanks for contributing to MediAI! Please fill out this template. -->

## Description

<!-- What does this PR do and why? -->

## Related issue

<!-- e.g. Closes #123 -->
Closes #

## Type of change

- [ ] 🐛 Bug fix (non-breaking change that fixes an issue)
- [ ] ✨ New feature (non-breaking change that adds functionality)
- [ ] 💥 Breaking change (fix or feature that changes existing behavior)
- [ ] 📖 Documentation update
- [ ] 🧪 Test / eval addition
- [ ] 🔧 Refactor / chore / CI

## How has this been tested?

<!-- Commands you ran and what you observed. -->

```bash
# backend
ruff check . && mypy app && pytest -q
# frontend
npm run lint && npm run build
```

## Checklist

- [ ] My commits follow the [Conventional Commits](https://www.conventionalcommits.org/) convention
- [ ] I ran the lint, type, and test checks locally and they pass
- [ ] I added/updated tests for my changes
- [ ] I updated documentation (README / docs / data-file comments) where needed
- [ ] I did **not** commit any secrets, credentials, or real patient data (PHI)

## Medical-safety checklist

- [ ] No output is presented as a **diagnosis**; the "decision support, not diagnosis" stance holds
- [ ] All disclaimers remain intact on affected result surfaces
- [ ] Clinical thresholds/ranges changed only in the **YAML data files** (with a `source`), not hardcoded in Python
- [ ] Uncertainty / abstention behavior is preserved (no bare top-1 labels)

## Screenshots (if UI change)

<!-- Before / after -->
