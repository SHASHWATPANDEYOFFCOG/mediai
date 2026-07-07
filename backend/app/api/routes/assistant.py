"""Agentic assistant route (Phase 4).

`POST /assistant/ask` answers a question by routing to the right tool over Phases 1–3. Optional
`report_id` / `patient_id` give the assistant the context it needs (summaries, reasoning, trends);
the answer includes a transparent tool trace and any citations.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status

from app.api.deps import assistant_service_dep, current_user_dep, repository_dep
from app.core.security import CurrentUser
from app.schemas.assistant import AssistantAnswer, AssistantQuery
from app.services.assistant import AssistantService
from app.store import InMemoryReportRepository

router = APIRouter(prefix="/assistant", tags=["assistant"])


@router.post("/ask", response_model=AssistantAnswer)
def assistant_ask(
    body: AssistantQuery,
    user: CurrentUser = Depends(current_user_dep),
    assistant: AssistantService = Depends(assistant_service_dep),
    repo: InMemoryReportRepository = Depends(repository_dep),
) -> AssistantAnswer:
    report = None
    if body.report_id:
        report = repo.get(body.report_id)
        if report is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="report not found")
        owner = repo.owner_of(body.report_id)
        if owner != user.subject and not user.role_at_least("clinician"):
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="not authorized")

    patient_reports = None
    if body.patient_id:
        owner = None if user.role_at_least("clinician") else user.subject
        patient_reports = repo.reports_for_patient(body.patient_id, owner=owner)

    return assistant.ask(body, report=report, patient_reports=patient_reports)
