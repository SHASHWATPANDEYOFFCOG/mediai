"""PHI de-identification (Phase-1 hardening stub).

Runs on ingest so that anything persisted or (later) sent to a model is de-identified first. The
regex layer always runs; Microsoft Presidio is used when installed for stronger NER-based PHI
detection. Trade-off: regex is deterministic and dependency-free but coarse; Presidio catches
names/locations regex misses at the cost of a heavier dependency — hence it's optional.

NOTE: no de-identification is perfect. This is a safety layer for a synthetic-data prototype, not
a HIPAA Safe Harbor guarantee.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

# Coarse but useful patterns for common direct identifiers.
_PATTERNS: list[tuple[str, re.Pattern]] = [
    ("EMAIL", re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.-]+\b")),
    ("PHONE", re.compile(r"\b(?:\+?\d{1,2}[\s-]?)?\(?\d{3}\)?[\s-]?\d{3}[\s-]?\d{4}\b")),
    ("SSN", re.compile(r"\b\d{3}-\d{2}-\d{4}\b")),
    ("MRN", re.compile(r"\b(?:MRN|Medical Record(?: No| Number)?)\s*[:#]?\s*\w+\b", re.I)),
    ("DATE", re.compile(r"\b\d{1,2}[/-]\d{1,2}[/-]\d{2,4}\b")),
]


@dataclass
class DeidResult:
    text: str
    entities_found: list[str] = field(default_factory=list)


def deidentify(text: str) -> DeidResult:
    """Return a redacted copy of ``text`` plus the list of PHI entity types redacted."""
    found: list[str] = []
    redacted = text
    for label, pattern in _PATTERNS:
        if pattern.search(redacted):
            found.append(label)
            redacted = pattern.sub(f"[{label}]", redacted)

    redacted, presidio_found = _presidio_pass(redacted)
    found.extend(presidio_found)
    return DeidResult(text=redacted, entities_found=sorted(set(found)))


def _presidio_pass(text: str) -> tuple[str, list[str]]:  # pragma: no cover - optional dep
    try:
        from presidio_analyzer import AnalyzerEngine
        from presidio_anonymizer import AnonymizerEngine
    except ImportError:
        return text, []
    analyzer = AnalyzerEngine()
    anonymizer = AnonymizerEngine()
    results = analyzer.analyze(text=text, language="en")
    if not results:
        return text, []
    anonymized = anonymizer.anonymize(text=text, analyzer_results=results)
    return anonymized.text, sorted({r.entity_type for r in results})
