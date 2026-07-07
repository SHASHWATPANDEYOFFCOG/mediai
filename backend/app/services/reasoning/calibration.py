"""Confidence calibration (temperature scaling).

Raw model/rule confidences are usually miscalibrated. Temperature scaling on the logit is the
standard single-parameter fix (Guo et al., 2017): fit T on a held-out validation set by minimizing
NLL/ECE, then apply at inference. T=1.0 is identity (default until we fit it). This module keeps
the seam so Phase-2 fine-tuning can drop in a fitted temperature without touching call sites.
"""

from __future__ import annotations

import math


def apply_temperature(confidence: float, temperature: float) -> float:
    """Scale a probability via temperature on its logit. T>1 softens toward 0.5; T<1 sharpens."""
    if temperature == 1.0:
        return confidence
    p = min(max(confidence, 1e-6), 1.0 - 1e-6)
    logit = math.log(p / (1.0 - p))
    scaled = logit / temperature
    return 1.0 / (1.0 + math.exp(-scaled))


class Calibrator:
    def __init__(self, temperature: float = 1.0) -> None:
        self.temperature = temperature

    def __call__(self, confidence: float) -> float:
        return apply_temperature(confidence, self.temperature)
