"""Auth STUB: JWT (short-lived access) + RBAC roles.

This is deliberately minimal — a real deployment must replace the demo credential check with a
proper identity provider, add refresh-token rotation, revocation, and per-tenant isolation. The
*shape* (short-lived JWT + role claim + dependency-injected current user) is production-correct so
Phase 6 can harden it without changing call sites.
"""

from __future__ import annotations

import time
import uuid
from dataclasses import dataclass

import jwt

from app.config import Settings

# RBAC roles, least → most privileged. Order matters for `role_at_least`.
ROLE_ORDER = ["patient", "clinician", "admin"]


@dataclass(frozen=True)
class CurrentUser:
    subject: str
    role: str
    tenant: str = "default"

    def role_at_least(self, required: str) -> bool:
        try:
            return ROLE_ORDER.index(self.role) >= ROLE_ORDER.index(required)
        except ValueError:
            return False


class AuthError(Exception):
    """Raised on invalid credentials or tokens; mapped to 401 at the API layer."""


def authenticate(email: str, password: str, settings: Settings) -> CurrentUser:
    """Demo credential check. Replace with a real IdP.

    Trade-off: a fixed demo user keeps the portfolio app runnable with zero setup; the cost is
    that it is obviously not production auth (hence the loud naming and the stub comments).
    """
    if email == settings.demo_user and password == settings.demo_password:
        return CurrentUser(subject=email, role=settings.demo_role, tenant=settings.demo_tenant)
    raise AuthError("invalid credentials")


def _encode(user: CurrentUser, settings: Settings, token_type: str, minutes: int) -> str:
    now = int(time.time())
    payload = {
        "sub": user.subject,
        "role": user.role,
        "tenant": user.tenant,
        "type": token_type,
        "iat": now,
        "exp": now + minutes * 60,
        "jti": uuid.uuid4().hex,
    }
    return jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)


def create_access_token(user: CurrentUser, settings: Settings) -> str:
    return _encode(user, settings, "access", settings.access_token_minutes)


def create_refresh_token(user: CurrentUser, settings: Settings) -> str:
    return _encode(user, settings, "refresh", settings.refresh_token_minutes)


def decode_token(token: str, settings: Settings, *, expected_type: str = "access") -> CurrentUser:
    try:
        payload = jwt.decode(token, settings.jwt_secret, algorithms=[settings.jwt_algorithm])
    except jwt.PyJWTError as exc:  # expired, bad signature, malformed…
        raise AuthError(f"invalid token: {exc}") from exc
    if payload.get("type") != expected_type:
        raise AuthError("wrong token type")
    return CurrentUser(
        subject=payload["sub"],
        role=payload.get("role", "patient"),
        tenant=payload.get("tenant", "default"),
    )
