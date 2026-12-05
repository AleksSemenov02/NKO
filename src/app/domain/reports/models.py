"""Доменные сущности модуля reports."""

from dataclasses import dataclass
from datetime import date, datetime
from enum import StrEnum


class ReportStatus(StrEnum):
    DRAFT = "черновик"
    APPROVED = "утверждён"


@dataclass(frozen=True, slots=True)
class ReportSummary:
    indicators_total: int
    indicators_with_target: int
    warnings: tuple[str, ...]


@dataclass(slots=True)
class Report:
    """Снимок отчёта: summary и completeness фиксируются при формировании."""

    report_id: str
    project_id: str
    period_start: date
    period_end: date
    status: ReportStatus
    summary: ReportSummary
    completeness_pct: int
    created_at: datetime
    approved_at: datetime | None = None

    def approve(self, approved_at: datetime) -> None:
        self.status = ReportStatus.APPROVED
        self.approved_at = approved_at
