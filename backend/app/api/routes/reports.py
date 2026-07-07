"""Report routes: upload a document → parse/extract/flag, then fetch structured results."""

from __future__ import annotations

import tempfile
import uuid
from pathlib import Path

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from fastapi.responses import PlainTextResponse

from app.api.deps import (
    current_user_dep,
    pipeline_dep,
    reasoning_service_dep,
    repository_dep,
    settings_dep,
)
from app.config import Settings
from app.core.audit import get_audit_log
from app.core.disclaimer import DISCLAIMER
from app.core.security import CurrentUser
from app.schemas.lab import Sex
from app.schemas.reasoning import ReasoningResult
from app.schemas.report import PatientContext, ReportResult, UploadResponse
from app.services.interop import to_fhir_bundle, to_hl7v2_oru
from app.services.parsing import ParsingError
from app.services.pipeline import Pipeline, build_report_result, failed_report_result
from app.services.reasoning import ReasoningService
from app.store import InMemoryReportRepository

router = APIRouter(prefix="/reports", tags=["reports"])


@router.post("/upload", response_model=UploadResponse, status_code=status.HTTP_201_CREATED)
async def upload_report(
    file: UploadFile = File(..., description="Lab PDF / image / text document"),
    age: float | None = Form(default=None, ge=0, le=120),
    sex: Sex = Form(default=Sex.unknown),
    patient_id: str | None = Form(default=None, description="Group reports for trends"),
    user: CurrentUser = Depends(current_user_dep),
    settings: Settings = Depends(settings_dep),
    pipeline: Pipeline = Depends(pipeline_dep),
    repo: InMemoryReportRepository = Depends(repository_dep),
) -> UploadResponse:
    filename = file.filename or "upload"
    content = await file.read()
    if len(content) > settings.max_upload_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"file exceeds {settings.max_upload_mb} MB limit",
        )
    if not content:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="empty file")

    report_id = uuid.uuid4().hex
    patient = _patient_from_form(age, sex)

    suffix = Path(filename).suffix
    tmp_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
            tmp.write(content)
            tmp_path = Path(tmp.name)
        output = pipeline.run(tmp_path, filename, patient)
        report = build_report_result(report_id, filename, output, patient_id=patient_id)
    except ParsingError as exc:
        report = failed_report_result(report_id, filename, str(exc))
    finally:
        if tmp_path is not None:
            tmp_path.unlink(missing_ok=True)

    repo.save(report, owner=user.subject)
    get_audit_log().record(
        actor=user.subject,
        tenant=user.tenant,
        action="report.create",
        resource=f"report/{report_id}",
        detail=f"status={report.status.value}",
    )
    return UploadResponse(report_id=report_id, status=report.status, disclaimer=DISCLAIMER)


@router.get("/{report_id}", response_model=ReportResult)
def get_report(
    report_id: str,
    user: CurrentUser = Depends(current_user_dep),
    repo: InMemoryReportRepository = Depends(repository_dep),
) -> ReportResult:
    report = repo.get(report_id)
    if report is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="report not found")
    # RBAC: owner can always view; clinicians/admins may view any report.
    owner = repo.owner_of(report_id)
    if owner != user.subject and not user.role_at_least("clinician"):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="not authorized")
    return report


@router.get("/{report_id}/reasoning", response_model=ReasoningResult)
def get_reasoning(
    report_id: str,
    user: CurrentUser = Depends(current_user_dep),
    repo: InMemoryReportRepository = Depends(repository_dep),
    reasoner: ReasoningService = Depends(reasoning_service_dep),
) -> ReasoningResult:
    """Phase-2 reasoning for a report: differentials + dual summaries. Computed on first request,
    then cached. Never diagnostic — see the returned disclaimer."""
    report = repo.get(report_id)
    if report is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="report not found")
    owner = repo.owner_of(report_id)
    if owner != user.subject and not user.role_at_least("clinician"):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="not authorized")

    cached = repo.get_reasoning(report_id)
    if cached is not None:
        return cached
    result = reasoner.analyze(report)
    repo.save_reasoning(report_id, result)
    return result


@router.get("/{report_id}/fhir", tags=["interop"])
def report_fhir(
    report_id: str,
    user: CurrentUser = Depends(current_user_dep),
    repo: InMemoryReportRepository = Depends(repository_dep),
) -> dict:
    """Export the report as a FHIR R4 Bundle (DiagnosticReport + Observations)."""
    return to_fhir_bundle(_authorized_report(report_id, user, repo))


@router.get("/{report_id}/hl7", response_class=PlainTextResponse, tags=["interop"])
def report_hl7(
    report_id: str,
    user: CurrentUser = Depends(current_user_dep),
    repo: InMemoryReportRepository = Depends(repository_dep),
) -> str:
    """Export the report as an HL7 v2 ORU^R01 message."""
    return to_hl7v2_oru(_authorized_report(report_id, user, repo))


@router.delete("/{report_id}", status_code=status.HTTP_200_OK)
def erase_report(
    report_id: str,
    user: CurrentUser = Depends(current_user_dep),
    repo: InMemoryReportRepository = Depends(repository_dep),
) -> dict:
    """Right-to-erasure for a single report."""
    _authorized_report(report_id, user, repo)  # 404/403 as appropriate
    erased = repo.erase_report(report_id)
    get_audit_log().record(
        actor=user.subject,
        tenant=user.tenant,
        action="report.erase",
        resource=f"report/{report_id}",
    )
    return {"report_id": report_id, "erased": erased}


@router.get("", response_model=list[ReportResult])
def list_reports(
    user: CurrentUser = Depends(current_user_dep),
    repo: InMemoryReportRepository = Depends(repository_dep),
) -> list[ReportResult]:
    return repo.list_for_user(user.subject)


def _patient_from_form(age: float | None, sex: Sex) -> PatientContext | None:
    if age is None and sex == Sex.unknown:
        return None  # let the extractor try to read age/sex from the document
    return PatientContext(age=age, sex=sex, source="user")


def _authorized_report(
    report_id: str, user: CurrentUser, repo: InMemoryReportRepository
) -> ReportResult:
    report = repo.get(report_id)
    if report is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="report not found")
    owner = repo.owner_of(report_id)
    if owner != user.subject and not user.role_at_least("clinician"):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="not authorized")
    return report
