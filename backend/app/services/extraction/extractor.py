"""Deterministic lab-value extraction.

Strategy: read the parsed document line by line, pull one (label, value, unit) candidate per line
from either a pipe/markdown table row or a free-text "Label: value unit" pattern, then KEEP ONLY
candidates whose label matches a known analyte. Matching-to-known-analytes is the safety filter —
we never invent results for text we don't understand.

This is intentionally rule-based (regex + a synonym table), not an LLM. For numeric lab values
that is safer, fully testable, and cheaper. A learned NER layer (PubMedBERT/ClinicalBERT) is the
documented upgrade path for messier narrative text; it slots in behind this same interface.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from app.schemas.lab import LabResult, Sex
from app.schemas.report import PatientContext
from app.services.extraction.reference_ranges import ReferenceRangeService, get_reference_service
from app.services.parsing.models import ParsedDocument

# A pure number, optionally prefixed with a </> qualifier (e.g. "<0.01", ">90").
PURE_NUM = re.compile(r"^[<>]?\s*\d+(?:\.\d+)?$")
# "9.2 g/dL" style: number then a unit token inside one cell.
NUM_THEN_UNIT = re.compile(r"^[<>]?\s*(?P<value>\d+(?:\.\d+)?)\s+(?P<unit>[A-Za-zµμ%].*\S)\s*$")
# Free-text value + optional unit. Unit must start with a letter, %, or a "10^n/..." token.
# The (?<![A-Za-z]) guard stops us grabbing a digit that's part of an analyte name (e.g. the "1"
# in "A1c", "B12", "T4") — we want the real value that follows.
FREE = re.compile(
    r"(?<![A-Za-z])(?P<value>[<>]?\d+(?:\.\d+)?)\s*"
    r"(?P<unit>%|10\^\d+/[A-Za-zµμ]+|[A-Za-zµμ][A-Za-z0-9µμ]*(?:[/^*.][A-Za-z0-9µμ.^*]+)*)?"
)
# A cell that looks like a unit (has a letter or %) rather than a number or a "13-17" range.
UNIT_LIKE = re.compile(r"[A-Za-zµμ%]")
# Inline result flags we strip before parsing a cell, e.g. "9.2 (L)" or "12 H".
RESULT_FLAG = re.compile(
    r"\b(HH|LL|H|L|A|N|high|low|abnormal|normal)\b|\((?:H|L|HH|LL|A|N)\)", re.I
)

AGE_RE = re.compile(r"\bage\s*[:\-]?\s*(\d{1,3})\b", re.I)
AGE_YO_RE = re.compile(r"\b(\d{1,3})\s*(?:-?\s*year[s]?\s*-?\s*old|\s*yo|\s*y/o)\b", re.I)
SEX_RE = re.compile(r"\b(?:sex|gender)\s*[:\-]?\s*(male|female|m|f)\b", re.I)
SEX_WORD_RE = re.compile(r"\b(male|female)\b", re.I)
COLLECTED_RE = re.compile(
    r"\b(?:collected|collection date|date collected|specimen (?:date|collected)|drawn|reported)"
    r"\s*(?:on)?\s*[:\-]?\s*(\d{4}-\d{2}-\d{2}|\d{1,2}[/-]\d{1,2}[/-]\d{2,4})",
    re.I,
)


def extract_collected_date(text: str) -> str | None:
    """Best-effort specimen/collection date → ISO (YYYY-MM-DD), the time axis for trends."""
    m = COLLECTED_RE.search(text)
    return _to_iso(m.group(1)) if m else None


def _to_iso(raw: str) -> str | None:
    raw = raw.strip()
    if re.match(r"^\d{4}-\d{2}-\d{2}$", raw):
        return raw
    parts = re.split(r"[/-]", raw)
    if len(parts) != 3:
        return None
    try:
        mm, dd, yy = int(parts[0]), int(parts[1]), int(parts[2])
    except ValueError:
        return None
    if yy < 100:
        yy += 2000
    if mm > 12 and dd <= 12:  # looks like DD/MM — swap
        mm, dd = dd, mm
    if not (1 <= mm <= 12 and 1 <= dd <= 31):
        return None
    return f"{yy:04d}-{mm:02d}-{dd:02d}"


@dataclass
class _Candidate:
    label: str
    value: float
    qualifier: str  # "", "<" or ">"
    unit: str | None
    from_table: bool
    source_text: str


class LabExtractor:
    def __init__(self, service: ReferenceRangeService | None = None) -> None:
        self.service = service or get_reference_service()

    # ── public API ────────────────────────────────────────────────────────────
    def extract(
        self, document: ParsedDocument, patient: PatientContext | None = None
    ) -> tuple[list[LabResult], PatientContext]:
        text = document.full_text
        patient = self._resolve_patient(text, patient)

        results: list[LabResult] = []
        seen: set[str] = set()
        for raw in text.splitlines():
            cand = self._parse_line(raw)
            if cand is None:
                continue
            match = self.service.match_analyte(cand.label)
            if match is None:
                continue
            analyte_key, match_type = match
            if analyte_key in seen:
                continue  # keep the first occurrence of each analyte
            seen.add(analyte_key)
            results.append(self._build_result(analyte_key, match_type, cand, patient))
        return results, patient

    # ── line parsing ──────────────────────────────────────────────────────────
    def _parse_line(self, raw: str) -> _Candidate | None:
        line = raw.strip().lstrip("#*->• ").strip()
        if not line:
            return None
        if "|" in line:
            return self._parse_table_row(line)
        return self._parse_free_text(line)

    def _parse_table_row(self, line: str) -> _Candidate | None:
        cells = [c.strip() for c in line.split("|")]
        cells = [c for c in cells if c and not set(c) <= set("-: ")]  # drop md separator cells
        if len(cells) < 2:
            return None
        label = cells[0]
        value = qualifier = unit = None
        idx = None
        for i, cell in enumerate(cells[1:], start=1):
            clean = RESULT_FLAG.sub("", cell).strip()
            if PURE_NUM.match(clean):
                qualifier, value = _split_qualifier(clean)
                idx = i
                break
            m = NUM_THEN_UNIT.match(clean)
            if m:
                qualifier, value = _split_qualifier(m.group("value"))
                unit = m.group("unit").strip()
                idx = i
                break
        if value is None or idx is None:
            return None
        if unit is None and idx + 1 < len(cells):
            nxt = cells[idx + 1].strip()
            if UNIT_LIKE.search(nxt) and not PURE_NUM.match(nxt) and "-" not in nxt:
                unit = nxt
        return _Candidate(label, float(value), qualifier, unit, from_table=True, source_text=line)

    def _parse_free_text(self, line: str) -> _Candidate | None:
        # Only consider lines that plausibly have a "label <number>" shape.
        m = FREE.search(line)
        if not m:
            return None
        label = line[: m.start()].strip(" :\t-=")
        if not label:
            return None
        qualifier, value = _split_qualifier(m.group("value"))
        unit = (m.group("unit") or "").strip() or None
        return _Candidate(label, float(value), qualifier, unit, from_table=False, source_text=line)

    # ── result assembly ───────────────────────────────────────────────────────
    def _build_result(
        self, analyte_key: str, match_type: str, cand: _Candidate, patient: PatientContext
    ) -> LabResult:
        analyte = self.service.analytes[analyte_key]
        conv = self.service.convert(analyte_key, cand.value, cand.unit)
        flagged = self.service.flag(analyte_key, conv.value, patient.age, patient.sex)

        notes: list[str] = []
        if conv.note:
            notes.append(conv.note)
        notes.extend(flagged.notes)
        if cand.qualifier:
            notes.append(f"reported as '{cand.qualifier}{_fmt(cand.value)}' (censored value)")

        confidence = self._confidence(match_type, conv.recognized, cand.from_table)
        confidence *= flagged.confidence_factor

        return LabResult(
            analyte=analyte_key,
            display_name=analyte.display_name,
            loinc=analyte.loinc,
            value=round(conv.value, 4),
            unit=conv.unit,
            original_value=cand.value,
            original_unit=cand.unit,
            flag=flagged.flag,
            reference_range=flagged.reference,
            delta=flagged.delta,
            band_position=flagged.band_position,
            confidence=round(min(max(confidence, 0.0), 0.98), 3),
            source_text=cand.source_text,
            notes=notes,
        )

    @staticmethod
    def _confidence(match_type: str, unit_recognized: bool, from_table: bool) -> float:
        c = 0.5
        c += 0.3 if unit_recognized else 0.05
        c += 0.15 if match_type == "exact" else 0.0
        c += 0.05 if from_table else 0.0
        return c

    # ── patient context ───────────────────────────────────────────────────────
    def _resolve_patient(self, text: str, patient: PatientContext | None) -> PatientContext:
        # User-supplied context always wins; only fill gaps from the document.
        age = patient.age if patient else None
        sex = patient.sex if patient else Sex.unknown
        source = patient.source if patient else "unspecified"

        if age is None:
            doc_age = self._extract_age(text)
            if doc_age is not None:
                age = doc_age
                source = "document"
        if sex == Sex.unknown:
            doc_sex = self._extract_sex(text)
            if doc_sex != Sex.unknown:
                sex = doc_sex
                source = "document" if source != "user" else source

        if patient and (patient.age is not None or patient.sex != Sex.unknown):
            source = "user"
        return PatientContext(age=age, sex=sex, source=source)

    @staticmethod
    def _extract_age(text: str) -> float | None:
        m = AGE_RE.search(text) or AGE_YO_RE.search(text)
        if m:
            try:
                val = float(m.group(1))
                if 0 <= val <= 120:
                    return val
            except ValueError:
                return None
        return None

    @staticmethod
    def _extract_sex(text: str) -> Sex:
        m = SEX_RE.search(text)
        token = None
        if m:
            token = m.group(1).lower()
        else:
            mw = SEX_WORD_RE.search(text)
            if mw:
                token = mw.group(1).lower()
        if token in ("male", "m"):
            return Sex.male
        if token in ("female", "f"):
            return Sex.female
        return Sex.unknown


def _split_qualifier(s: str) -> tuple[str, str]:
    s = s.strip()
    if s and s[0] in "<>":
        return s[0], s[1:].strip()
    return "", s


def _fmt(v: float) -> str:
    return f"{v:g}"
