from types import TracebackType
from typing import Self, TypeVar

from sqlalchemy.orm import Session, sessionmaker

from app.application.projects.ports import (
    EventRepository, IndicatorRepository, ProjectChangeRepository,
    ProjectRepository, ReferenceDataRepository
)
from app.application.reports.ports import ReportRepository
from app.application.unit_of_work import UnitOfWork
from app.datasource.projects.repositories import (
    SqlAlchemyEventRepository, SqlAlchemyIndicatorRepository,
    SqlAlchemyProjectChangeRepository, SqlAlchemyProjectRepository,
    SqlAlchemyReferenceDataRepository
)
from app.datasource.reports.repositories import SqlAlchemyReportRepository

T = TypeVar("T")


class SqlAlchemyUnitOfWork(UnitOfWork):
    """Одна сессия = одна транзакция. Экземпляр рассчитан на один запрос."""

    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._session_factory = session_factory
        self._session: Session | None = None
        self._projects: ProjectRepository | None = None
        self._project_changes: ProjectChangeRepository | None = None
        self._events: EventRepository | None = None
        self._indicators: IndicatorRepository | None = None
        self._reference_data: ReferenceDataRepository | None = None
        self._reports: ReportRepository | None = None

    def __enter__(self) -> Self:
        session = self._session_factory()
        self._session = session
        self._projects = SqlAlchemyProjectRepository(session)
        self._project_changes = SqlAlchemyProjectChangeRepository(session)
        self._events = SqlAlchemyEventRepository(session)
        self._indicators = SqlAlchemyIndicatorRepository(session)
        self._reference_data = SqlAlchemyReferenceDataRepository(session)
        self._reports = SqlAlchemyReportRepository(session)
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        session = self._require_session()
        try:
            session.rollback()
        finally:
            session.close()
            self._session = None

    def commit(self) -> None:
        self._require_session().commit()

    def rollback(self) -> None:
        self._require_session().rollback()

    @property
    def projects(self) -> ProjectRepository:
        return self._require(self._projects)

    @property
    def project_changes(self) -> ProjectChangeRepository:
        return self._require(self._project_changes)

    @property
    def events(self) -> EventRepository:
        return self._require(self._events)

    @property
    def indicators(self) -> IndicatorRepository:
        return self._require(self._indicators)

    @property
    def reference_data(self) -> ReferenceDataRepository:
        return self._require(self._reference_data)

    @property
    def reports(self) -> ReportRepository:
        return self._require(self._reports)

    def _require_session(self) -> Session:
        return self._require(self._session)

    @staticmethod
    def _require(value: T | None) -> T:
        if value is None:
            raise RuntimeError("UnitOfWork используется вне контекста 'with'")
        return value
