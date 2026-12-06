from datetime import date, datetime
from typing import Self

from pydantic import BaseModel, Field, model_validator

from app.application.reports.dto import BuildReportInput
from app.domain.reports.models import Report, ReportStatus
from app.presentation.common.schemas import Ident, StrictRequest


class ReportRequest(StrictRequest):
    project_id: Ident
    period_start: date
    period_end: date

    @model_validator(mode="after")
    def _period_in_order(self) -> Self:
        if self.period_end < self.period_start:
            raise ValueError("period_end не может быть раньше period_start")
        return self

    def to_input(self) -> BuildReportInput:
        return BuildReportInput(
            self.project_id, self.period_start, self.period_end
        )


class ReportSummaryResponse(BaseModel):
    indicators_total: int
    indicators_with_target: int
    warnings: list[str]


class ReportResponse(BaseModel):
    report_id: str = Field(serialization_alias="id")
    project_id: str
    status: ReportStatus
    period_start: date
    period_end: date
    summary: ReportSummaryResponse
    completeness_pct: int
    created_at: datetime
    approved_at: datetime | None

    @classmethod
    def from_domain(cls, report: Report) -> Self:
        return cls(
            report_id=report.report_id,
            project_id=report.project_id,
            status=report.status,
            period_start=report.period_start,
            period_end=report.period_end,
            summary=ReportSummaryResponse(
                indicators_total=report.summary.indicators_total,
                indicators_with_target=report.summary.indicators_with_target,
                warnings=list(report.summary.warnings),
            ),
            completeness_pct=report.completeness_pct,
            created_at=report.created_at,
            approved_at=report.approved_at,
        )
