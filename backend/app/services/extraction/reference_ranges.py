"""Loads the reference-range DATA file and turns (analyte, value, age, sex) into a flag.

All medical thresholds come from ``app/data/reference_ranges.yaml`` — never hardcoded here. This
module is pure logic over that data: analyte matching, age/sex band selection (with conservative
widening when context is unknown), unit conversion, and abnormality flagging with an explicit
`unknown` abstention state.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from functools import lru_cache

import yaml

from app.config import REFERENCE_RANGES_PATH
from app.schemas.lab import Flag, ReferenceRange, Sex
from app.services.extraction.units import ConversionResult, convert_to_canonical, normalize_unit

_ADULT_DEFAULT_AGE = 40.0


@dataclass(frozen=True)
class RangeBand:
    sex: str
    age_min: float
    age_max: float
    low: float | None
    high: float | None
    critical_low: float | None
    critical_high: float | None
    source: str | None


@dataclass(frozen=True)
class Analyte:
    key: str
    display_name: str
    loinc: str | None
    canonical_unit: str
    synonyms: tuple[str, ...]
    unit_aliases: dict[str, float]
    ranges: tuple[RangeBand, ...]


@dataclass
class ResolvedRange:
    low: float | None
    high: float | None
    critical_low: float | None
    critical_high: float | None
    unit: str
    sex: Sex
    age_min: float | None
    age_max: float | None
    source: str | None
    notes: list[str] = field(default_factory=list)
    confidence_factor: float = 1.0


@dataclass
class FlagResult:
    flag: Flag
    reference: ReferenceRange | None
    delta: float | None
    band_position: float | None
    notes: list[str]
    confidence_factor: float


def _norm_label(text: str) -> str:
    """Normalize an analyte label: lowercase, collapse spaces, drop edge punctuation."""
    text = text.lower().strip()
    text = re.sub(r"\s+", " ", text)
    return text.strip(" :\t-.")


def _strip_parenthetical(text: str) -> str:
    return re.sub(r"\([^)]*\)", "", text).strip()


class ReferenceRangeService:
    def __init__(self, data: dict) -> None:
        self.version: str = str(data.get("version", "unknown"))
        self.source_note: str = str(data.get("source_note", ""))
        self.analytes: dict[str, Analyte] = {}

        # Synonym index for exact matching; substring list for looser fallback (len>=4 only,
        # so short codes like 'k'/'na' never match inside unrelated words).
        self._exact_index: dict[str, str] = {}
        self._substr_terms: list[tuple[str, str]] = []

        for key, spec in (data.get("analytes") or {}).items():
            aliases = {
                normalize_unit(u): float(f) for u, f in (spec.get("unit_aliases") or {}).items()
            }
            bands = tuple(
                RangeBand(
                    sex=str(b.get("sex", "any")),
                    age_min=float(b.get("age_min", 0)),
                    age_max=float(b.get("age_max", 120)),
                    low=_opt_float(b.get("low")),
                    high=_opt_float(b.get("high")),
                    critical_low=_opt_float(b.get("critical_low")),
                    critical_high=_opt_float(b.get("critical_high")),
                    source=b.get("source"),
                )
                for b in (spec.get("ranges") or [])
            )
            synonyms = tuple(str(s) for s in (spec.get("synonyms") or []))
            analyte = Analyte(
                key=key,
                display_name=spec.get("display_name", key),
                loinc=spec.get("loinc"),
                canonical_unit=spec.get("canonical_unit", ""),
                synonyms=synonyms,
                unit_aliases=aliases,
                ranges=bands,
            )
            self.analytes[key] = analyte

            terms = {key, analyte.display_name, *synonyms}
            for term in terms:
                n = _norm_label(term)
                if n:
                    self._exact_index.setdefault(n, key)
                    if len(n) >= 4:
                        self._substr_terms.append((n, key))
        # Longest terms first so the most specific synonym wins a substring match.
        self._substr_terms.sort(key=lambda t: len(t[0]), reverse=True)

    # ── analyte matching ──────────────────────────────────────────────────────
    def match_analyte(self, label: str) -> tuple[str, str] | None:
        """Return (analyte_key, match_type) where match_type is 'exact' or 'fuzzy'."""
        n = _norm_label(label)
        if not n:
            return None
        if n in self._exact_index:
            return self._exact_index[n], "exact"
        stripped = _norm_label(_strip_parenthetical(n))
        if stripped and stripped in self._exact_index:
            return self._exact_index[stripped], "exact"
        for term, key in self._substr_terms:
            if re.search(rf"\b{re.escape(term)}\b", n):
                return key, "fuzzy"
        return None

    # ── unit conversion ───────────────────────────────────────────────────────
    def convert(self, analyte_key: str, value: float, unit: str | None) -> ConversionResult:
        a = self.analytes[analyte_key]
        return convert_to_canonical(a.canonical_unit, a.unit_aliases, value, unit)

    # ── range resolution ──────────────────────────────────────────────────────
    def resolve(self, analyte_key: str, age: float | None, sex: Sex) -> ResolvedRange | None:
        a = self.analytes[analyte_key]
        notes: list[str] = []
        factor = 1.0

        lookup_age = age
        if age is None:
            lookup_age = _ADULT_DEFAULT_AGE
            notes.append("age unknown; assumed adult")
            factor *= 0.9

        age_bands = [b for b in a.ranges if b.age_min <= lookup_age <= b.age_max]
        if not age_bands:
            return None

        sex_val = sex.value if isinstance(sex, Sex) else str(sex)

        # Prefer a band matching the known sex (or a sex-agnostic 'any' band).
        if sex_val in ("male", "female"):
            for b in age_bands:
                if b.sex in (sex_val, "any"):
                    return self._band_to_resolved(a, b, notes, factor)

        # Sex unknown (or no sex-specific band): use an 'any' band if present…
        for b in age_bands:
            if b.sex == "any":
                return self._band_to_resolved(a, b, notes, factor)

        # …otherwise widen the union of male/female bands (conservative: fewer false abnormals).
        note = (
            "sex unknown; using widened male/female range"
            if sex_val not in ("male", "female")
            else "no sex-specific band; using widened range"
        )
        notes.append(note)
        factor *= 0.85
        lows = [b.low for b in age_bands if b.low is not None]
        highs = [b.high for b in age_bands if b.high is not None]
        crit_lows = [b.critical_low for b in age_bands if b.critical_low is not None]
        crit_highs = [b.critical_high for b in age_bands if b.critical_high is not None]
        return ResolvedRange(
            low=min(lows) if lows else None,
            high=max(highs) if highs else None,
            critical_low=min(crit_lows) if crit_lows else None,
            critical_high=max(crit_highs) if crit_highs else None,
            unit=a.canonical_unit,
            sex=Sex.unknown,
            age_min=min(b.age_min for b in age_bands),
            age_max=max(b.age_max for b in age_bands),
            source="widened(" + ", ".join(sorted({b.sex for b in age_bands})) + ")",
            notes=notes,
            confidence_factor=factor,
        )

    def _band_to_resolved(
        self, a: Analyte, b: RangeBand, notes: list[str], factor: float
    ) -> ResolvedRange:
        return ResolvedRange(
            low=b.low,
            high=b.high,
            critical_low=b.critical_low,
            critical_high=b.critical_high,
            unit=a.canonical_unit,
            sex=Sex(b.sex) if b.sex in ("male", "female") else Sex.unknown,
            age_min=b.age_min,
            age_max=b.age_max,
            source=b.source,
            notes=list(notes),
            confidence_factor=factor,
        )

    # ── flagging ──────────────────────────────────────────────────────────────
    def flag(
        self, analyte_key: str, value_canonical: float, age: float | None, sex: Sex
    ) -> FlagResult:
        rr = self.resolve(analyte_key, age, sex)
        if rr is None:
            return FlagResult(
                flag=Flag.unknown,
                reference=None,
                delta=None,
                band_position=None,
                notes=["no reference range for this patient context"],
                confidence_factor=0.8,
            )

        flag = _classify(value_canonical, rr)
        delta = _delta(value_canonical, rr)
        band_pos = _band_position(value_canonical, rr)
        reference = ReferenceRange(
            low=rr.low,
            high=rr.high,
            critical_low=rr.critical_low,
            critical_high=rr.critical_high,
            unit=rr.unit,
            sex=rr.sex,
            age_min=rr.age_min,
            age_max=rr.age_max,
            source=rr.source,
        )
        return FlagResult(
            flag=flag,
            reference=reference,
            delta=delta,
            band_position=band_pos,
            notes=rr.notes,
            confidence_factor=rr.confidence_factor,
        )


def _classify(value: float, rr: ResolvedRange) -> Flag:
    if rr.critical_low is not None and value < rr.critical_low:
        return Flag.critical_low
    if rr.critical_high is not None and value > rr.critical_high:
        return Flag.critical_high
    if rr.low is not None and value < rr.low:
        return Flag.low
    if rr.high is not None and value > rr.high:
        return Flag.high
    return Flag.normal


def _delta(value: float, rr: ResolvedRange) -> float:
    if rr.low is not None and value < rr.low:
        return round(value - rr.low, 4)
    if rr.high is not None and value > rr.high:
        return round(value - rr.high, 4)
    return 0.0


def _band_position(value: float, rr: ResolvedRange) -> float | None:
    if rr.low is not None and rr.high is not None and rr.high > rr.low:
        return round((value - rr.low) / (rr.high - rr.low), 4)
    return None


def _opt_float(x) -> float | None:
    return None if x is None else float(x)


@lru_cache
def get_reference_service() -> ReferenceRangeService:
    """Load and cache the reference-range service from the packaged data file."""
    with open(REFERENCE_RANGES_PATH, encoding="utf-8") as fh:
        data = yaml.safe_load(fh)
    return ReferenceRangeService(data)
