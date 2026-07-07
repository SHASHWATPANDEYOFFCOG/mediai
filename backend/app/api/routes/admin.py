"""Admin/compliance routes (Phase 6): read the append-only audit log (tenant-scoped)."""

from __future__ import annotations

from fastapi import APIRouter, Depends

from app.api.deps import require_role
from app.core.audit import get_audit_log
from app.core.security import CurrentUser

router = APIRouter(prefix="/admin", tags=["admin"])

# Precompute the dependency (avoids a call in the argument default).
_admin_only = require_role("admin")


@router.get("/audit")
def read_audit(user: CurrentUser = Depends(_admin_only)) -> list[dict]:
    """Immutable audit events for the caller's tenant. Admin only."""
    return [e.to_dict() for e in get_audit_log().events(tenant=user.tenant)]
