"""FastAPI dependencies: settings, auth (JWT bearer + RBAC), repository, pipeline."""

from __future__ import annotations

from collections.abc import Callable

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.config import Settings, get_settings
from app.core.security import AuthError, CurrentUser, decode_token
from app.services.assistant import AssistantService
from app.services.imaging import ImagingService
from app.services.pipeline import Pipeline
from app.services.rag import RagService, get_rag_service
from app.services.reasoning import ReasoningService
from app.services.trends import TrendsService
from app.store import InMemoryReportRepository, get_repository

_bearer = HTTPBearer(auto_error=True)
_pipeline: Pipeline | None = None
_reasoning_service: ReasoningService | None = None
_assistant_service: AssistantService | None = None
_imaging_service: ImagingService | None = None


def settings_dep() -> Settings:
    return get_settings()


def repository_dep() -> InMemoryReportRepository:
    return get_repository()


def pipeline_dep() -> Pipeline:
    # Built once and reused (loads the parser + reference-range data a single time).
    global _pipeline
    if _pipeline is None:
        _pipeline = Pipeline()
    return _pipeline


def reasoning_service_dep() -> ReasoningService:
    # Built once (loads the reasoning rules and selects the provider a single time).
    global _reasoning_service
    if _reasoning_service is None:
        _reasoning_service = ReasoningService()
    return _reasoning_service


def rag_service_dep() -> RagService:
    # Built once (loads corpus + builds the hybrid index a single time; cached in the service).
    return get_rag_service()


def trends_service_dep() -> TrendsService:
    return TrendsService()


def assistant_service_dep() -> AssistantService:
    global _assistant_service
    if _assistant_service is None:
        _assistant_service = AssistantService()
    return _assistant_service


def imaging_service_dep() -> ImagingService:
    global _imaging_service
    if _imaging_service is None:
        _imaging_service = ImagingService()
    return _imaging_service


def current_user_dep(
    credentials: HTTPAuthorizationCredentials = Depends(_bearer),
    settings: Settings = Depends(settings_dep),
) -> CurrentUser:
    try:
        return decode_token(credentials.credentials, settings, expected_type="access")
    except AuthError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(exc),
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc


def require_role(required: str) -> Callable[[CurrentUser], CurrentUser]:
    """Dependency factory enforcing a minimum RBAC role."""

    def _dep(user: CurrentUser = Depends(current_user_dep)) -> CurrentUser:
        if not user.role_at_least(required):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"requires role '{required}' or higher",
            )
        return user

    return _dep
