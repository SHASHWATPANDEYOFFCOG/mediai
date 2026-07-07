"""Report persistence behind an interface.

Phase 1 ships an in-memory repository so the app runs with zero external services. The Protocol is
the seam: a Postgres-backed implementation (structured results + append-only audit log) drops in
for Phase 6 without touching the API routes. Trade-off: in-memory means results vanish on restart
and don't scale across workers — fine for a demo, explicitly not for production.
"""

from __future__ import annotations

import threading
from typing import Protocol

from app.schemas.reasoning import ReasoningResult
from app.schemas.report import ReportResult


class ReportRepository(Protocol):
    def save(self, report: ReportResult) -> None: ...
    def get(self, report_id: str) -> ReportResult | None: ...
    def list_for_user(self, subject: str) -> list[ReportResult]: ...
    def save_reasoning(self, report_id: str, result: ReasoningResult) -> None: ...
    def get_reasoning(self, report_id: str) -> ReasoningResult | None: ...


class InMemoryReportRepository:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._by_id: dict[str, ReportResult] = {}
        self._owner: dict[str, str] = {}
        self._reasoning: dict[str, ReasoningResult] = {}
        self._by_patient: dict[str, list[str]] = {}

    def save(self, report: ReportResult, owner: str = "") -> None:
        with self._lock:
            self._by_id[report.report_id] = report
            if owner:
                self._owner[report.report_id] = owner
            if report.patient_id:
                ids = self._by_patient.setdefault(report.patient_id, [])
                if report.report_id not in ids:
                    ids.append(report.report_id)

    def reports_for_patient(self, patient_id: str, owner: str | None = None) -> list[ReportResult]:
        """All reports for a patient, oldest first (by collected_date, then created_at)."""
        with self._lock:
            ids = list(self._by_patient.get(patient_id, []))
            reports = [self._by_id[rid] for rid in ids if rid in self._by_id]
        if owner is not None:
            reports = [r for r in reports if self._owner.get(r.report_id) == owner]
        return sorted(reports, key=lambda r: (r.collected_date or "", r.created_at.isoformat()))

    def get(self, report_id: str) -> ReportResult | None:
        with self._lock:
            return self._by_id.get(report_id)

    def owner_of(self, report_id: str) -> str | None:
        with self._lock:
            return self._owner.get(report_id)

    def list_for_user(self, subject: str) -> list[ReportResult]:
        with self._lock:
            ids = [rid for rid, owner in self._owner.items() if owner == subject]
            return [self._by_id[rid] for rid in ids if rid in self._by_id]

    def save_reasoning(self, report_id: str, result: ReasoningResult) -> None:
        with self._lock:
            self._reasoning[report_id] = result

    def get_reasoning(self, report_id: str) -> ReasoningResult | None:
        with self._lock:
            return self._reasoning.get(report_id)

    # ── right-to-erasure (Phase 6) ──────────────────────────────────────────
    def erase_report(self, report_id: str) -> bool:
        """Permanently remove a report and its derived data from every index."""
        with self._lock:
            existed = report_id in self._by_id
            report = self._by_id.pop(report_id, None)
            self._owner.pop(report_id, None)
            self._reasoning.pop(report_id, None)
            if report is not None and report.patient_id in self._by_patient:
                ids = self._by_patient[report.patient_id]
                if report_id in ids:
                    ids.remove(report_id)
                if not ids:
                    del self._by_patient[report.patient_id]
            return existed

    def erase_patient(self, patient_id: str, owner: str | None = None) -> int:
        """Erase all of a patient's reports (owner-scoped when given). Returns count erased."""
        with self._lock:
            ids = list(self._by_patient.get(patient_id, []))
            if owner is not None:
                ids = [rid for rid in ids if self._owner.get(rid) == owner]
        count = 0
        for rid in ids:
            if self.erase_report(rid):
                count += 1
        return count


_repository: InMemoryReportRepository | None = None


def get_repository() -> InMemoryReportRepository:
    """Process-wide singleton repository (swap for a DB-backed one in Phase 6)."""
    global _repository
    if _repository is None:
        _repository = InMemoryReportRepository()
    return _repository
