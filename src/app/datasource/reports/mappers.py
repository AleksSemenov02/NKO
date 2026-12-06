from app.datasource.entities import ReportRow
from app.domain.reports.models import Report, ReportStatus, ReportSummary


class ReportMapper:
    @staticmethod
    def to_domain(row: ReportRow) -> Report:
        return Report(
            report_id=row.report_id,
            project_id=row.project_id,
            period_start=row.period_start,
            period_end=row.period_end,
            status=ReportStatus(row.status),
            summary=ReportSummary(
                indicators_total=row.summary["indicators_total"],
                indicators_with_target=row.summary["indicators_with_target"],
                warnings=tuple(row.summary["warnings"]),
            ),
            completeness_pct=row.completeness_pct,
            created_at=row.created_at,
            approved_at=row.approved_at,
        )

    @staticmethod
    def to_row(report: Report) -> ReportRow:
        row = ReportRow(
            report_id=report.report_id, created_at=report.created_at
        )
        ReportMapper.copy_to_row(report, row)
        return row

    @staticmethod
    def copy_to_row(report: Report, row: ReportRow) -> None:
        row.project_id = report.project_id
        row.period_start = report.period_start
        row.period_end = report.period_end
        row.status = report.status.value
        row.completeness_pct = report.completeness_pct
        row.summary = {
            "indicators_total": report.summary.indicators_total,
            "indicators_with_target": report.summary.indicators_with_target,
            "warnings": list(report.summary.warnings),
        }
        row.approved_at = report.approved_at
