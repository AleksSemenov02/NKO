from sqlalchemy.orm import Session

from app.application.reports.ports import ReportRepository
from app.datasource.entities import ReportRow
from app.datasource.reports.mappers import ReportMapper
from app.domain.common.exceptions import EntityNotFoundError
from app.domain.reports.models import Report


class SqlAlchemyReportRepository(ReportRepository):
    def __init__(self, session: Session) -> None:
        self._session = session

    def add(self, report: Report) -> None:
        self._session.add(ReportMapper.to_row(report))

    def get(self, report_id: str) -> Report | None:
        row = self._session.get(ReportRow, report_id)
        return None if row is None else ReportMapper.to_domain(row)

    def get_for_update(self, report_id: str) -> Report | None:
        row = self._session.get(ReportRow, report_id, with_for_update=True)
        return None if row is None else ReportMapper.to_domain(row)

    def update(self, report: Report) -> None:
        row = self._session.get(ReportRow, report.report_id)
        if row is None:
            raise EntityNotFoundError(f"Отчёт {report.report_id} не найден")
        ReportMapper.copy_to_row(report, row)
