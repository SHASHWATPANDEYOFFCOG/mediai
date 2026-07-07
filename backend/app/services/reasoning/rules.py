"""Transparent rule engine: flagged labs → candidate conditions (the heuristic reasoner core).

Loads `reasoning_rules.yaml` and matches patterns of flagged values. Deterministic and auditable:
every differential lists exactly which flagged labs triggered it, and confidence is a simple,
inspectable function of base weight + present supporting findings, tempered by the extraction
confidence of the evidence.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from functools import lru_cache

import yaml

from app.config import REASONING_RULES_PATH
from app.schemas.lab import Flag, LabResult
from app.schemas.reasoning import Differential, Evidence, Likelihood

_LOW = {Flag.low, Flag.critical_low}
_HIGH = {Flag.high, Flag.critical_high}
_CRIT = {Flag.critical_low, Flag.critical_high}
_ABN = _LOW | _HIGH


def direction_matches(flag: Flag, direction: str) -> bool:
    return {
        "low": flag in _LOW,
        "high": flag in _HIGH,
        "critical": flag in _CRIT,
        "abnormal": flag in _ABN,
    }.get(direction, False)


def likelihood_for(confidence: float) -> Likelihood:
    if confidence >= 0.78:
        return Likelihood.probable
    if confidence >= 0.6:
        return Likelihood.likely
    if confidence >= 0.45:
        return Likelihood.possible
    return Likelihood.consider


@dataclass(frozen=True)
class _Cond:
    analyte: str
    direction: str


@dataclass(frozen=True)
class Rule:
    id: str
    condition: str
    icd10: str | None
    required: tuple[_Cond, ...]
    any_of: tuple[_Cond, ...]
    supporting: tuple[_Cond, ...]
    base_confidence: float
    per_support: float
    max_confidence: float
    patient: str
    clinician: str
    next_steps: str | None


@dataclass
class RuleEngine:
    version: str
    rules: list[Rule] = field(default_factory=list)

    def evaluate(self, results: list[LabResult]) -> list[Differential]:
        by_analyte = {r.analyte: r for r in results}

        def match(cond: _Cond) -> LabResult | None:
            r = by_analyte.get(cond.analyte)
            return r if (r is not None and direction_matches(r.flag, cond.direction)) else None

        differentials: list[Differential] = []
        for rule in self.rules:
            req = [match(c) for c in rule.required]
            if any(m is None for m in req):
                continue
            any_matches = [m for c in rule.any_of if (m := match(c)) is not None]
            if rule.any_of and not any_matches:
                continue
            supp = [m for c in rule.supporting if (m := match(c)) is not None]

            evidence_results = _dedupe([*[m for m in req if m], *any_matches, *supp])
            raw = min(rule.max_confidence, rule.base_confidence + rule.per_support * len(supp))
            avg_conf = sum(e.confidence for e in evidence_results) / len(evidence_results)
            confidence = round(raw * (0.75 + 0.25 * avg_conf), 3)
            urgent = any(e.flag in _CRIT for e in evidence_results)

            differentials.append(
                Differential(
                    condition=rule.condition,
                    icd10=rule.icd10,
                    likelihood=likelihood_for(confidence),
                    confidence=confidence,
                    urgent=urgent,
                    rationale=_rationale(evidence_results),
                    evidence=[_to_evidence(e) for e in evidence_results],
                    next_steps=rule.next_steps,
                )
            )

        differentials.sort(key=lambda d: (not d.urgent, -d.confidence))
        return differentials

    def rule_by_id(self, rule_id: str) -> Rule | None:
        return next((r for r in self.rules if r.id == rule_id), None)


def _dedupe(items: list[LabResult]) -> list[LabResult]:
    seen: set[str] = set()
    out: list[LabResult] = []
    for r in items:
        if r.analyte not in seen:
            seen.add(r.analyte)
            out.append(r)
    return out


def _rationale(evidence: list[LabResult]) -> str:
    parts = [
        f"{e.display_name} {_fmt(e.value)} {e.unit} ({e.flag.value.replace('_', ' ')})"
        for e in evidence
    ]
    return "Supported by: " + ", ".join(parts) + "."


def _to_evidence(r: LabResult) -> Evidence:
    return Evidence(
        analyte=r.analyte,
        display_name=r.display_name,
        value=r.value,
        unit=r.unit,
        flag=r.flag,
        relation="supporting",
    )


def _fmt(v: float) -> str:
    return f"{v:g}"


def _parse_conds(items) -> tuple[_Cond, ...]:
    return tuple(_Cond(analyte=i["analyte"], direction=i["direction"]) for i in (items or []))


@lru_cache
def get_rule_engine() -> RuleEngine:
    with open(REASONING_RULES_PATH, encoding="utf-8") as fh:
        data = yaml.safe_load(fh)
    rules = [
        Rule(
            id=r["id"],
            condition=r["condition"],
            icd10=r.get("icd10"),
            required=_parse_conds(r.get("required")),
            any_of=_parse_conds(r.get("any_of")),
            supporting=_parse_conds(r.get("supporting")),
            base_confidence=float(r.get("base_confidence", 0.5)),
            per_support=float(r.get("per_support", 0.0)),
            max_confidence=float(r.get("max_confidence", 0.9)),
            patient=r.get("patient", ""),
            clinician=r.get("clinician", ""),
            next_steps=r.get("next_steps"),
        )
        for r in (data.get("rules") or [])
    ]
    return RuleEngine(version=str(data.get("version", "unknown")), rules=rules)
