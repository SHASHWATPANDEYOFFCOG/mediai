"""Compute per-analyte longitudinal trends from a patient's reports.

Direction is judged by distance-from-normal-band over time, so "rising" vs "falling" is correctly
interpreted per analyte (e.g. a falling eGFR is worsening; a falling glucose toward range is
improving). Deterministic, CPU-only.
"""

from __future__ import annotations

from app.core.disclaimer import DISCLAIMER
from app.schemas.lab import Flag, LabResult, ReferenceRange
from app.schemas.report import ReportResult
from app.schemas.trends import AnalyteTrend, TrendDirection, TrendPoint, TrendsResult

_NORMAL = Flag.normal


class TrendsService:
    def compute(self, patient_id: str, reports: list[ReportResult]) -> TrendsResult:
        reports = [r for r in reports if r.results]
        if not reports:
            return TrendsResult(
                patient_id=patient_id,
                n_reports=0,
                analytes=[],
                summary="No reports with lab values for this patient yet.",
                disclaimer=DISCLAIMER,
            )

        dated = [(self._date_of(r), r) for r in reports]
        dated.sort(key=lambda x: x[0])
        latest = dated[-1][1]

        # Gather each analyte's points across all reports, in date order.
        series: dict[str, list[tuple[str, ReportResult, LabResult]]] = {}
        for date, r in dated:
            for lab in r.results:
                series.setdefault(lab.analyte, []).append((date, r, lab))

        analytes: list[AnalyteTrend] = []
        for analyte in {lab.analyte for lab in latest.results}:
            pts = series.get(analyte, [])
            if not pts:
                continue
            analytes.append(self._build_trend(pts))

        analytes.sort(key=lambda a: (a.direction != TrendDirection.worsening, a.display_name))

        return TrendsResult(
            patient_id=patient_id,
            n_reports=len(reports),
            date_range=[dated[0][0], dated[-1][0]],
            analytes=analytes,
            summary=self._summary(analytes, len(reports)),
            disclaimer=DISCLAIMER,
        )

    def _build_trend(self, pts: list[tuple[str, ReportResult, LabResult]]) -> AnalyteTrend:
        points = [
            TrendPoint(date=d, report_id=r.report_id, value=lab.value, unit=lab.unit, flag=lab.flag)
            for d, r, lab in pts
        ]
        distances = [_distance_from_band(lab.value, lab.reference_range) for _, _, lab in pts]
        first_lab, latest_lab = pts[0][2], pts[-1][2]
        direction = _direction(points, distances)
        note = None
        if len(points) < 2:
            note = "single data point — no trend yet"
        return AnalyteTrend(
            analyte=latest_lab.analyte,
            display_name=latest_lab.display_name,
            unit=latest_lab.unit,
            loinc=latest_lab.loinc,
            points=points,
            direction=direction,
            latest_flag=latest_lab.flag,
            first_value=first_lab.value,
            latest_value=latest_lab.value,
            absolute_change=round(latest_lab.value - first_lab.value, 4),
            note=note,
        )

    @staticmethod
    def _date_of(r: ReportResult) -> str:
        return r.collected_date or r.created_at.isoformat()[:10]

    @staticmethod
    def _summary(analytes: list[AnalyteTrend], n_reports: int) -> str:
        worsening = [a.display_name for a in analytes if a.direction == TrendDirection.worsening]
        improving = [a.display_name for a in analytes if a.direction == TrendDirection.improving]
        parts = [f"Across {n_reports} report(s): "]
        parts.append(f"{len(worsening)} worsening, {len(improving)} improving.")
        if worsening:
            parts.append(" Worsening: " + ", ".join(worsening[:6]) + ".")
        return "".join(parts)


def _distance_from_band(value: float, rr: ReferenceRange | None) -> float | None:
    if rr is None:
        return None
    if rr.low is not None and value < rr.low:
        return rr.low - value
    if rr.high is not None and value > rr.high:
        return value - rr.high
    return 0.0


def _direction(points: list[TrendPoint], distances: list[float | None]) -> TrendDirection:
    if len(points) < 2:
        if points and points[0].flag == _NORMAL:
            return TrendDirection.normal
        return TrendDirection.unknown
    if all(p.flag == _NORMAL for p in points):
        return TrendDirection.normal
    d0, dn = distances[0], distances[-1]
    if d0 is None or dn is None:
        return TrendDirection.unknown
    scale = max(abs(d0), abs(dn), 1e-9)
    diff = dn - d0
    if diff < -0.1 * scale:
        return TrendDirection.improving
    if diff > 0.1 * scale:
        return TrendDirection.worsening
    return TrendDirection.stable
