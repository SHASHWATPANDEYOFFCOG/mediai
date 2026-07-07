"""Auth routes (STUB identity provider).

`POST /auth/token` exchanges demo credentials for a short-lived access token + refresh token.
Replace the demo credential check (in app.core.security) with a real IdP before any real use.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status

from app.api.deps import current_user_dep, settings_dep
from app.config import Settings
from app.core.audit import get_audit_log
from app.core.security import (
    AuthError,
    CurrentUser,
    authenticate,
    create_access_token,
    create_refresh_token,
)
from app.schemas.auth import LoginRequest, TokenResponse

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/token", response_model=TokenResponse)
def login(body: LoginRequest, settings: Settings = Depends(settings_dep)) -> TokenResponse:
    try:
        user = authenticate(body.email, body.password, settings)
    except AuthError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="invalid credentials",
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc
    get_audit_log().record(
        actor=user.subject, tenant=user.tenant, action="auth.login", resource=user.subject
    )
    return TokenResponse(
        access_token=create_access_token(user, settings),
        refresh_token=create_refresh_token(user, settings),
        role=user.role,
    )


@router.get("/me")
def me(user: CurrentUser = Depends(current_user_dep)) -> dict:
    return {"subject": user.subject, "role": user.role}
