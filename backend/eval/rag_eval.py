"""RAGAS-style RAG eval harness (CPU, runs on the default stack).

Reports proxies for the standard RAG quality dimensions on a gold QA set:
  - context recall (hit@k): did retrieval surface a relevant chunk?
  - context precision:      fraction of retrieved chunks that are relevant.
  - answer relevance:       fraction of expected keywords present in the answer.
  - faithfulness:           the answer's own faithfulness score (extractive → 1.0).
  - abstention accuracy:    out-of-scope questions must be abstained on.

Run:  python -m eval.rag_eval
Add gold items to eval/gold/rag_qa.gold.json to grow coverage. These are proxy metrics on a demo
corpus — not a substitute for a real RAGAS/human evaluation on a representative dataset.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from app.services.rag import get_rag_service

BACKEND_DIR = Path(__file__).resolve().parent.parent
DEFAULT_GOLD = BACKEND_DIR / "eval" / "gold" / "rag_qa.gold.json"


def _mean(xs: list[float]) -> float:
    return sum(xs) / len(xs) if xs else 0.0


def evaluate(gold_path: Path) -> dict:
    gold = json.loads(gold_path.read_text(encoding="utf-8"))
    svc = get_rag_service()

    hits, precisions, answer_rel, faiths = [], [], [], []
    abstain_correct, abstain_total = 0, 0

    for item in gold["items"]:
        q = item["question"]
        if item.get("out_of_scope"):
            abstain_total += 1
            ans = svc.answer(q)
            abstain_correct += 1 if ans.abstained else 0
            continue

        retrieved = svc.retriever.retrieve(q)
        retrieved_ids = [rc.chunk.id for rc in retrieved]
        relevant = set(item.get("relevant", []))

        hits.append(1.0 if (relevant & set(retrieved_ids)) else 0.0)
        if retrieved_ids:
            precisions.append(len(relevant & set(retrieved_ids)) / len(retrieved_ids))

        ans = svc.answer(q)
        kws = [k.lower() for k in item.get("keywords", [])]
        if kws:
            present = sum(1 for k in kws if k in ans.answer.lower())
            answer_rel.append(present / len(kws))
        faiths.append(ans.faithfulness)

    return {
        "n_in_scope": len(hits),
        "context_recall_hit@k": round(_mean(hits), 3),
        "context_precision": round(_mean(precisions), 3),
        "answer_relevance_keywords": round(_mean(answer_rel), 3),
        "faithfulness": round(_mean(faiths), 3),
        "abstention_accuracy": round(abstain_correct / abstain_total, 3) if abstain_total else None,
    }


def main() -> None:
    ap = argparse.ArgumentParser(description="MediAI RAG eval (RAGAS-style)")
    ap.add_argument("--gold", type=Path, default=DEFAULT_GOLD)
    args = ap.parse_args()

    metrics = evaluate(args.gold)
    print(f"Gold file: {args.gold.name}")
    for k, v in metrics.items():
        print(f"  {k:28s}: {v}")


if __name__ == "__main__":
    main()
