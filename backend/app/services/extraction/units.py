"""Deterministic, data-driven unit normalization.

Conversions are per-analyte (they depend on molecular weight etc.), so the multipliers live in
the reference-range data file, not here. This module only applies them. Being deterministic makes
unit handling testable and auditable — no model guesses at chemistry.
"""

from __future__ import annotations

from dataclasses import dataclass


def normalize_unit(unit: str) -> str:
    """Canonical string form for matching: lowercase, spaces removed, micro-sign → 'u'."""
    return unit.strip().lower().replace("µ", "u").replace("μ", "u").replace(" ", "")


@dataclass
class ConversionResult:
    value: float
    unit: str  # canonical unit
    recognized: bool  # True when the reported unit was a known alias / the canonical unit
    note: str | None = None


def convert_to_canonical(
    canonical_unit: str,
    unit_aliases: dict[str, float],
    value: float,
    reported_unit: str | None,
) -> ConversionResult:
    """Convert ``value`` (in ``reported_unit``) into the analyte's canonical unit.

    ``unit_aliases`` maps normalized reported-unit → multiplier such that
    ``canonical_value = reported_value * multiplier``. Unknown/missing units are passed through
    unchanged and flagged (``recognized=False``) so downstream confidence can be reduced rather
    than silently trusting an unconvertible number.
    """
    canon_norm = normalize_unit(canonical_unit)

    if reported_unit is None or not reported_unit.strip():
        return ConversionResult(
            value=value,
            unit=canonical_unit,
            recognized=False,
            note=f"unit missing; assumed {canonical_unit}",
        )

    key = normalize_unit(reported_unit)
    if key in unit_aliases:
        return ConversionResult(
            value=value * unit_aliases[key], unit=canonical_unit, recognized=True
        )
    if key == canon_norm:
        return ConversionResult(value=value, unit=canonical_unit, recognized=True)

    return ConversionResult(
        value=value,
        unit=canonical_unit,
        recognized=False,
        note=f"unrecognized unit '{reported_unit}'; assumed {canonical_unit}",
    )
