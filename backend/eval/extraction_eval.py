"""Extraction eval harness — per-analyte detection precision/recall + flag accuracy.

Runs the real extractor against a gold-labeled document and reports:
  - Detection: did we extract each expected analyte? (precision / recall / F1)
  - Value MAE: mean absolute error of extracted values vs gold (on matched analytes)
  - Flag accuracy: fraction of matched analytes whose abnormality flag matches gold

Run:  python -m eval.extraction_eval
This is deliberately runnable on the bundled sample so the harness is exercised, not hypothetical.
Point `--gold` at more labeled docs to grow coverage.
"""

from __future__ import annotations

import argparse
import json
from dataclasses import dataclass
from pathlib import Path

from app.schemas.lab import Sex
from app.schemas.report import PatientContext
from app.services.extraction.extractor import LabExtractor
from app.services.parsing.models import ParsedDocument

BACKEND_DIR = Path(__file__).resolve().parent.parent
DEFAULT_GOLD = BACKEND_DIR / "eval" / "gold" / "sample_lab_report.gold.json"


@dataclass
class Metrics:
    tp: int = 0
    fp: int = 0
    fn: int = 0
    value_abs_errors: list[float] | None = None
    flag_correct: int = 0
    flag_total: int = 0

    def __post_init__(self):
        if self.value_abs_errors is None:
            self.value_abs_errors = []

    @property
    def precision(self) -> float:
        return self.tp / (self.tp + self.fp) if (self.tp + self.fp) else 0.0

    @property
    def recall(self) -> float:
        return self.tp / (self.tp + self.fn) if (self.tp + self.fn) else 0.0

    @property
    def f1(self) -> float:
        p, r = self.precision, self.recall
        return 2 * p * r / (p + r) if (p + r) else 0.0

    @property
    def value_mae(self) -> float:
        errors = self.value_abs_errors or []
        return sum(errors) / len(errors) if errors else 0.0

    @property
    def flag_accuracy(self) -> float:
        return self.flag_correct / self.flag_total if self.flag_total else 0.0


def evaluate(gold_path: Path) -> Metrics:
    gold = json.loads(gold_path.read_text(encoding="utf-8"))
    doc_path = BACKEND_DIR / gold["document"]
    text = doc_path.read_text(encoding="utf-8")

    patient = None
    if "patient" in gold:
        p = gold["patient"]
        patient = PatientContext(age=p.get("age"), sex=Sex(p.get("sex", "unknown")), source="user")

    results, _ = LabExtractor().extract(ParsedDocument(full_text=text, backend="eval"), patient)
    pred = {r.analyte: r for r in results}
    gold_by_key = {g["analyte"]: g for g in gold["labels"]}

    m = Metrics()
    for key, g in gold_by_key.items():
        if key in pred:
            m.tp += 1
            r = pred[key]
            m.value_abs_errors.append(abs(r.value - float(g["value"])))
            m.flag_total += 1
            if r.flag.value == g["flag"]:
                m.flag_correct += 1
        else:
            m.fn += 1
    for key in pred:
        if key not in gold_by_key:
            m.fp += 1
    return m


def main() -> None:
    ap = argparse.ArgumentParser(description="MediAI extraction eval")
    ap.add_argument("--gold", type=Path, default=DEFAULT_GOLD)
    args = ap.parse_args()

    m = evaluate(args.gold)
    print(f"Gold file:        {args.gold.name}")
    print(
        f"Detection  P/R/F1: {m.precision:.3f} / {m.recall:.3f} / {m.f1:.3f}  "
        f"(tp={m.tp} fp={m.fp} fn={m.fn})"
    )
    print(f"Value MAE:         {m.value_mae:.4f} (canonical units)")
    print(f"Flag accuracy:     {m.flag_accuracy:.3f} ({m.flag_correct}/{m.flag_total})")


if __name__ == "__main__":
    main()
