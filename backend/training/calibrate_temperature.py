"""Fit a confidence-calibration temperature (CPU, stdlib only — runnable today).

Temperature scaling (Guo et al., 2017): find T that minimizes NLL of predicted confidences vs
observed correctness on a validation set. Report Expected Calibration Error (ECE) before/after.
Then set MEDIAI_REASONING_TEMPERATURE=<T> so `Calibrator` applies it at inference.

Input JSONL rows: {"confidence": 0.0-1.0, "label": 0 or 1}   (label = was the differential correct)

    python -m training.calibrate_temperature --data data/calib.jsonl
    python -m training.calibrate_temperature --demo      # runs on synthetic overconfident data
"""

from __future__ import annotations

import argparse
import json
import math
import random
from pathlib import Path

EPS = 1e-6


def _logit(p: float) -> float:
    p = min(max(p, EPS), 1 - EPS)
    return math.log(p / (1 - p))


def _sigmoid(x: float) -> float:
    return 1.0 / (1.0 + math.exp(-x))


def scale(p: float, t: float) -> float:
    return _sigmoid(_logit(p) / t)


def nll(pairs: list[tuple[float, int]], t: float) -> float:
    total = 0.0
    for p, y in pairs:
        q = min(max(scale(p, t), EPS), 1 - EPS)
        total -= y * math.log(q) + (1 - y) * math.log(1 - q)
    return total / max(len(pairs), 1)


def ece(pairs: list[tuple[float, int]], t: float, bins: int = 10) -> float:
    buckets: list[list[tuple[float, int]]] = [[] for _ in range(bins)]
    for p, y in pairs:
        q = scale(p, t)
        idx = min(bins - 1, int(q * bins))
        buckets[idx].append((q, y))
    n = len(pairs)
    err = 0.0
    for b in buckets:
        if not b:
            continue
        conf = sum(q for q, _ in b) / len(b)
        acc = sum(y for _, y in b) / len(b)
        err += (len(b) / n) * abs(conf - acc)
    return err


def fit_temperature(pairs: list[tuple[float, int]]) -> float:
    """Coarse grid + local refine over T in [0.2, 8]. NLL is smooth in T here → robust enough."""
    best_t, best = 1.0, nll(pairs, 1.0)
    t = 0.2
    while t <= 8.0:
        v = nll(pairs, t)
        if v < best:
            best, best_t = v, t
        t += 0.05
    # Refine around best_t.
    lo, hi = max(0.05, best_t - 0.1), best_t + 0.1
    t = lo
    while t <= hi:
        v = nll(pairs, t)
        if v < best:
            best, best_t = v, t
        t += 0.005
    return round(best_t, 3)


def load(path: Path) -> list[tuple[float, int]]:
    pairs = []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        row = json.loads(line)
        pairs.append((float(row["confidence"]), int(row["label"])))
    return pairs


def demo_data(n: int = 400) -> list[tuple[float, int]]:
    """Synthetic overconfident predictor: true accuracy lags stated confidence."""
    random.seed(0)
    pairs = []
    for _ in range(n):
        conf = random.uniform(0.5, 0.98)
        true_p = conf * 0.75  # systematically overconfident
        pairs.append((conf, 1 if random.random() < true_p else 0))
    return pairs


def main() -> None:
    ap = argparse.ArgumentParser(description="Fit reasoning confidence temperature")
    ap.add_argument("--data", type=Path)
    ap.add_argument("--demo", action="store_true")
    args = ap.parse_args()

    if args.demo:
        pairs = demo_data()
    elif args.data:
        pairs = load(args.data)
    else:
        raise SystemExit("Provide --data path/to/calib.jsonl or --demo")

    if not pairs:
        raise SystemExit("No calibration pairs found.")

    t = fit_temperature(pairs)
    print(f"n={len(pairs)}")
    print(f"NLL  @T=1.0: {nll(pairs, 1.0):.4f}   @T={t}: {nll(pairs, t):.4f}")
    print(f"ECE  @T=1.0: {ece(pairs, 1.0):.4f}   @T={t}: {ece(pairs, t):.4f}")
    print(f"\nFitted temperature T = {t}")
    print(f"Set:  MEDIAI_REASONING_TEMPERATURE={t}")


if __name__ == "__main__":
    main()
