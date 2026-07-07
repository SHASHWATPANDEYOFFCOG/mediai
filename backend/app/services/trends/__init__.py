"""Longitudinal trends — PHASE 4.

Turns a patient's series of reports into per-analyte time series and a trend direction judged
against the normal band. Deterministic and CPU-only; no model needed.
"""

from app.services.trends.service import TrendsService

__all__ = ["TrendsService"]
