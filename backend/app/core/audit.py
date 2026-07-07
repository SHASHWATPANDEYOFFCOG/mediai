"""Append-only audit log (Phase 6 compliance).

Records who did what to which resource. In-memory and append-only by design — `record` is the only
mutator; there is no update/delete. A production build persists these to a WORM/immutable store
(e.g. append-only table, object-lock bucket) and ships them to a SIEM.
"""

from __future__ import annotations

import threading
from dataclasses import asdict, dataclass
from datetime import UTC, datetime


@dataclass(frozen=True)
class AuditEvent:
    ts: str
    actor: str
    tenant: str
    action: str
    resource: str
    detail: str = ""

    def to_dict(self) -> dict:
        return asdict(self)


class AuditLog:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._events: list[AuditEvent] = []

    def record(
        self, *, actor: str, tenant: str, action: str, resource: str, detail: str = ""
    ) -> AuditEvent:
        event = AuditEvent(
            ts=datetime.now(UTC).isoformat(),
            actor=actor,
            tenant=tenant,
            action=action,
            resource=resource,
            detail=detail,
        )
        with self._lock:
            self._events.append(event)
        return event

    def events(self, tenant: str | None = None) -> list[AuditEvent]:
        with self._lock:
            events = list(self._events)  # copy — callers cannot mutate the log
        return [e for e in events if tenant is None or e.tenant == tenant]


_audit: AuditLog | None = None


def get_audit_log() -> AuditLog:
    global _audit
    if _audit is None:
        _audit = AuditLog()
    return _audit
