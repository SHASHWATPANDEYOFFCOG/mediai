"""RAG routes: grounded, cited Q&A over the medical knowledge base (Phase 3).

`POST /rag/query` answers a question. If `report_id` is supplied, the query is expanded with that
report's abnormal analytes — this is the follow-up Q&A path ("explain my results"), grounding
retrieval in the patient's actual findings while still citing the knowledge base.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status

from app.api.deps import current_user_dep, rag_service_dep, repository_dep
from app.core.security import CurrentUser
from app.schemas.lab import Flag
from app.schemas.rag import RagAnswer, RagQuery, RagStatus
from app.services.rag import RagService
from app.store import InMemoryReportRepository

router = APIRouter(prefix="/rag", tags=["rag"])

_ABNORMAL = {Flag.low, Flag.high, Flag.critical_low, Flag.critical_high}


@router.get("/status", response_model=RagStatus)
def rag_status(
    user: CurrentUser = Depends(current_user_dep),
    rag: RagService = Depends(rag_service_dep),
) -> RagStatus:
    return rag.status()


@router.post("/query", response_model=RagAnswer)
def rag_query(
    body: RagQuery,
    user: CurrentUser = Depends(current_user_dep),
    rag: RagService = Depends(rag_service_dep),
    repo: InMemoryReportRepository = Depends(repository_dep),
) -> RagAnswer:
    expand_terms: list[str] = []
    if body.report_id:
        report = repo.get(body.report_id)
        if report is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="report not found")
        owner = repo.owner_of(body.report_id)
        if owner != user.subject and not user.role_at_least("clinician"):
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="not authorized")
        # Expand the query with the patient's abnormal analytes (follow-up grounding).
        expand_terms = [r.display_name for r in report.results if r.flag in _ABNORMAL]

    return rag.answer(body.question, expand_terms)
