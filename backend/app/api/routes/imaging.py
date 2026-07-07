"""Image analysis route (Phase 5).

`POST /images/analyze` accepts an image (X-ray/ECG/…), returns non-diagnostic quality metrics and,
on CPU, an explicit abstention from diagnostic findings. With `report_id`, the result is fused with
that report's lab reasoning. MedSigLIP findings + Grad-CAM appear only when the GPU backend is on.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status

from app.api.deps import current_user_dep, imaging_service_dep, repository_dep, settings_dep
from app.config import Settings
from app.core.security import CurrentUser
from app.schemas.imaging import ImageAnalysis, Modality
from app.services.imaging import ImagingService
from app.store import InMemoryReportRepository

router = APIRouter(prefix="/images", tags=["imaging"])


@router.post("/analyze", response_model=ImageAnalysis)
async def analyze_image(
    file: UploadFile = File(..., description="Medical image (X-ray/ECG/CT/MRI)"),
    modality: Modality = Form(default=Modality.unknown),
    report_id: str | None = Form(default=None, description="Fuse with this report's labs"),
    user: CurrentUser = Depends(current_user_dep),
    settings: Settings = Depends(settings_dep),
    imaging: ImagingService = Depends(imaging_service_dep),
    repo: InMemoryReportRepository = Depends(repository_dep),
) -> ImageAnalysis:
    content = await file.read()
    if not content:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="empty file")
    if len(content) > settings.max_image_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"image exceeds {settings.max_image_mb} MB limit",
        )

    report = None
    if report_id:
        report = repo.get(report_id)
        if report is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="report not found")
        owner = repo.owner_of(report_id)
        if owner != user.subject and not user.role_at_least("clinician"):
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="not authorized")

    return imaging.analyze(content, file.filename, modality, report=report)
