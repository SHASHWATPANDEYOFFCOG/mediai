# Eval harness

Two runnable harnesses. Both work today on the bundled synthetic sample; both are structured so a
real benchmark drops in by pointing them at more data.

## Extraction eval — `python -m eval.extraction_eval`

Runs the real `LabExtractor` against a gold-labeled document and reports:

- **Detection precision / recall / F1** — did we extract each expected analyte, with no spurious
  extras?
- **Value MAE** — mean absolute error of extracted (unit-normalized) values vs gold.
- **Flag accuracy** — fraction of matched analytes whose abnormality flag matches gold.

Gold format: `eval/gold/*.gold.json` (see `sample_lab_report.gold.json`). Add more labeled docs to
grow coverage, then `--gold path/to/file.gold.json`.

```
$ python -m eval.extraction_eval
Detection  P/R/F1: 1.000 / 1.000 / 1.000  (tp=15 fp=0 fn=0)
Value MAE:         0.0000 (canonical units)
Flag accuracy:     1.000 (15/15)
```

## Parsing eval — `python -m eval.parsing_eval`

OmniDocBench-style rubric (arXiv:2412.07626). Implemented: **normalized text edit distance** +
a runnable harness. Marked TODO (need table/layout ground truth): **Table TEDS** and
**reading-order accuracy**.

- `python -m eval.parsing_eval` — self-check: parse the bundled sample, score vs itself (≈0.0).
- `python -m eval.parsing_eval --dataset path/to/omnidocbench` — score `(input, <stem>.md)` pairs.

## RAG eval (RAGAS-style) — `python -m eval.rag_eval`

Runs the default CPU RAG stack against a gold QA set (`eval/gold/rag_qa.gold.json`) and reports
proxies for the standard RAG dimensions:

- **context recall (hit@k)** — did retrieval surface a relevant chunk?
- **context precision** — fraction of retrieved chunks that are relevant.
- **answer relevance** — fraction of expected keywords present in the answer.
- **faithfulness** — answer support against retrieved context (extractive → 1.0).
- **abstention accuracy** — out-of-scope questions must be abstained on.

```
$ python -m eval.rag_eval
  context_recall_hit@k        : 1.0
  context_precision           : 0.361
  answer_relevance_keywords   : 0.833
  faithfulness                : 1.0
  abstention_accuracy         : 1.0
```

> These numbers on synthetic data are sanity checks, not clinical validation. Real evaluation needs
> a diverse, labeled, held-out corpus and clinical review.
