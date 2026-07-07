"""Phase-1 orchestration: parse → de-identify → extract → flag → assemble result.

De-identification runs on the parsed text for the privacy signal and to produce the redacted copy
we retain, while extraction runs on the original text so redaction can't degrade value parsing.
Each stage is swappable (parser backend, extractor) so Phase 2+ (reasoning/RAG) can wrap this
without rewriting it.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

from app.core.disclaimer import DISCLAIMER
from app.schemas.lab import Flag, LabResult
from app.schemas.report import (
    ParseMeta,
    PatientContext,
    ReportResult,
    ReportStatus,
)
from app.services.deid import DeidResult, deidentify
from app.services.extraction.extractor import LabExtractor, extract_collected_date
from app.services.parsing import DocumentParser, ParsedDocument, get_parser
from app.services.parsing.preprocess import downscale_if_large

_ABNORMAL_FLAGS = {Flag.low, Flag.high, Flag.critical_low, Flag.critical_high}
_CRITICAL_FLAGS = {Flag.critical_low, Flag.critical_high}


def _debug_dump(text: str) -> None:
    """Write the parsed text to MEDIAI_DEBUG_DUMP when set (diagnostics only)."""
    import os

    path = os.environ.get("MEDIAI_DEBUG_DUMP")
    if not path:
        return
    try:
        Path(path).write_text(text, encoding="utf-8")
    except Exception:
        pass


@dataclass
class PipelineOutput:
    document: ParsedDocument
    deid: DeidResult
    results: list[LabResult]
    patient: PatientContext
    collected_date: str | None = None


class Pipeline:
    def __init__(
        self,
        parser: DocumentParser | None = None,
        extractor: LabExtractor | None = None,
    ) -> None:
        self.parser = parser or get_parser()
        self.extractor = extractor or LabExtractor()

    def run(
        self, file_path: Path, filename: str, patient: PatientContext | None = None
    ) -> PipelineOutput:
        # Downscale oversized images first so OCR stays within memory (avoids native crashes).
        parse_path = downscale_if_large(file_path, filename)
        try:
            document = self.parser.parse(parse_path, filename)
        finally:
            if parse_path != file_path:
                parse_path.unlink(missing_ok=True)
        _debug_dump(document.full_text)
        deid = deidentify(document.full_text)
        results, resolved_patient = self.extractor.extract(document, patient)
        collected = extract_collected_date(document.full_text)
        return PipelineOutput(
            document=document,
            deid=deid,
            results=results,
            patient=resolved_patient,
            collected_date=collected,
        )


def build_report_result(
    report_id: str,
    filename: str | None,
    output: PipelineOutput,
    patient_id: str | None = None,
) -> ReportResult:
    doc = output.document
    n_abnormal = sum(1 for r in output.results if r.flag in _ABNORMAL_FLAGS)
    n_critical = sum(1 for r in output.results if r.flag in _CRITICAL_FLAGS)
    return ReportResult(
        report_id=report_id,
        status=ReportStatus.completed,
        created_at=datetime.now(UTC),
        patient_id=patient_id,
        collected_date=output.collected_date,
        filename=filename,
        patient=output.patient,
        parse_meta=ParseMeta(
            parser_backend=doc.backend,
            n_chars=doc.n_chars,
            n_tables=doc.n_tables,
            reading_order_confidence=doc.reading_order_confidence,
        ),
        results=output.results,
        n_abnormal=n_abnormal,
        n_critical=n_critical,
        disclaimer=DISCLAIMER,
    )


def failed_report_result(report_id: str, filename: str | None, error: str) -> ReportResult:
    return ReportResult(
        report_id=report_id,
        status=ReportStatus.failed,
        created_at=datetime.now(UTC),
        filename=filename,
        patient=PatientContext(),
        results=[],
        error=error,
        disclaimer=DISCLAIMER,
    )
