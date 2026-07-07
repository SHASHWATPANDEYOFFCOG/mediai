"""Patient + longitudinal-trend routes (Phase 4).

Reports are grouped by the `patient_id` supplied at upload. `GET /patients/{id}/trends` returns
per-analyte time series with a direction judged against the normal band.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status

from app.api.deps import current_user_dep, repository_dep, trends_service_dep
from app.core.audit import get_audit_log
from app.core.security import CurrentUser
from app.schemas.report import ReportResult
from app.schemas.trends import TrendsResult
from app.services.trends import TrendsService
from app.store import InMemoryReportRepository

router = APIRouter(prefix="/patients", tags=["patients"])


@router.get("/{patient_id}/reports", response_model=list[ReportResult])
def patient_reports(
    patient_id: str,
    user: CurrentUser = Depends(current_user_dep),
    repo: InMemoryReportRepository = Depends(repository_dep),
) -> list[ReportResult]:
    owner = None if user.role_at_least("clinician") else user.subject
    return repo.reports_for_patient(patient_id, owner=owner)


@router.get("/{patient_id}/trends", response_model=TrendsResult)
def patient_trends(
    patient_id: str,
    user: CurrentUser = Depends(current_user_dep),
    repo: InMemoryReportRepository = Depends(repository_dep),
    trends: TrendsService = Depends(trends_service_dep),
) -> TrendsResult:
    owner = None if user.role_at_least("clinician") else user.subject
    reports = repo.reports_for_patient(patient_id, owner=owner)
    if not reports:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="no reports for this patient"
        )
    return trends.compute(patient_id, reports)


@router.delete("/{patient_id}", status_code=status.HTTP_200_OK)
def erase_patient(
    patient_id: str,
    user: CurrentUser = Depends(current_user_dep),
    repo: InMemoryReportRepository = Depends(repository_dep),
) -> dict:
    """Right-to-erasure (GDPR): permanently delete all of a patient's reports + derived data."""
    owner = None if user.role_at_least("clinician") else user.subject
    count = repo.erase_patient(patient_id, owner=owner)
    get_audit_log().record(
        actor=user.subject,
        tenant=user.tenant,
        action="patient.erase",
        resource=f"patient/{patient_id}",
        detail=f"erased {count} report(s)",
    )
    return {"patient_id": patient_id, "erased": count}
