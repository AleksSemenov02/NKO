from app.domain.common.exceptions import (
    ReportAlreadyApprovedError,
    ReportIncompleteError
)
from app.domain.reports.interfaces import SubmitPolicy
from app.domain.reports.models import Report, ReportStatus


class MinCompletenessSubmitPolicy(SubmitPolicy):
    """Утвердить можно только черновик с completeness_pct >= порога."""

    def __init__(self, min_completeness_pct: int = 90) -> None:
        self._min = min_completeness_pct

    def ensure_can_submit(self, report: Report) -> None:
        if report.status is ReportStatus.APPROVED:
            raise ReportAlreadyApprovedError("Отчёт уже утверждён")
        if report.completeness_pct < self._min:
            raise ReportIncompleteError(
                f"Полнота отчёта {report.completeness_pct}% "
                f"ниже требуемых {self._min}%"
            )
