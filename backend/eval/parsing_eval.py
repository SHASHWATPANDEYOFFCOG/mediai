"""Parsing eval harness — OmniDocBench-style rubric (stub with a working metric core).

OmniDocBench (CVPR 2025, arXiv:2412.07626) scores end-to-end document parsing on:
  - text edit distance (normalized),
  - Table TEDS (Tree-Edit-Distance-based Similarity),
  - reading-order accuracy.

This module implements the text edit-distance metric and a runnable harness over (input, reference)
pairs, so a real benchmark drops in by pointing `--dataset` at OmniDocBench-formatted data. TEDS and
reading-order are left as clearly-marked TODOs (they need table-tree and layout ground truth).

Run:  python -m eval.parsing_eval          # self-check on the bundled sample
      python -m eval.parsing_eval --dataset path/to/omnidocbench
"""

from __future__ import annotations

import argparse
from pathlib import Path

from app.services.parsing import get_parser

BACKEND_DIR = Path(__file__).resolve().parent.parent


def normalized_edit_distance(pred: str, ref: str) -> float:
    """Levenshtein distance normalized by reference length → 0.0 (identical) … 1.0 (worst).

    OmniDocBench reports edit distance; lower is better. We normalize so it's comparable across
    documents of different lengths.
    """
    a, b = pred.strip(), ref.strip()
    if not a and not b:
        return 0.0
    la, lb = len(a), len(b)
    prev = list(range(lb + 1))
    for i in range(1, la + 1):
        cur = [i] + [0] * lb
        for j in range(1, lb + 1):
            cost = 0 if a[i - 1] == b[j - 1] else 1
            cur[j] = min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + cost)
        prev = cur
    return prev[lb] / max(lb, 1)


def teds(_pred_tables, _ref_tables) -> float:  # pragma: no cover - Phase-later
    """TODO: Table TEDS. Requires parsed table trees + ground-truth table trees.
    Implement with an HTML/otsl tree edit-distance similarity (see OmniDocBench eval code)."""
    raise NotImplementedError("Table TEDS not implemented in this scaffold.")


def reading_order_accuracy(_pred_blocks, _ref_blocks) -> float:  # pragma: no cover - Phase-later
    """TODO: reading-order accuracy. Requires ordered block ground truth."""
    raise NotImplementedError("Reading-order accuracy not implemented in this scaffold.")


def run_self_check() -> None:
    """Parse the bundled sample and score it against itself → text edit distance ≈ 0.
    Proves the harness + metric run end to end without needing an external dataset."""
    parser = get_parser()
    sample = BACKEND_DIR / "samples" / "sample_lab_report.txt"
    ref = sample.read_text(encoding="utf-8")
    doc = parser.parse(sample, sample.name)
    dist = normalized_edit_distance(doc.full_text, ref)
    print(f"Parser backend:       {doc.backend}")
    print(f"Chars parsed:         {doc.n_chars}")
    print(f"Text edit distance:   {dist:.4f}  (0.0 = identical to reference)")
    print("Table TEDS:           [not implemented -- needs table-tree ground truth]")
    print("Reading-order acc.:   [not implemented -- needs ordered-block ground truth]")


def run_dataset(dataset: Path) -> None:  # pragma: no cover - needs external data
    """Score every (doc, reference) pair in an OmniDocBench-style dataset directory.
    Expects `*.pdf`/`*.png`/… inputs each paired with a `<stem>.md` reference file."""
    parser = get_parser()
    refs = sorted(dataset.glob("*.md"))
    if not refs:
        print(f"No reference *.md files found in {dataset}")
        return
    scores = []
    for ref_path in refs:
        stem = ref_path.stem
        candidates = [p for p in dataset.glob(f"{stem}.*") if p.suffix != ".md"]
        if not candidates:
            continue
        doc = parser.parse(candidates[0], candidates[0].name)
        dist = normalized_edit_distance(doc.full_text, ref_path.read_text(encoding="utf-8"))
        scores.append(dist)
        print(f"{stem:40s} edit_distance={dist:.4f}")
    if scores:
        print(f"\nMean text edit distance over {len(scores)} docs: {sum(scores) / len(scores):.4f}")


def main() -> None:
    ap = argparse.ArgumentParser(description="MediAI parsing eval (OmniDocBench-style)")
    ap.add_argument("--dataset", type=Path, default=None, help="OmniDocBench-style dir")
    args = ap.parse_args()
    if args.dataset:
        run_dataset(args.dataset)
    else:
        run_self_check()


if __name__ == "__main__":
    main()
