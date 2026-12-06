from abc import ABC, abstractmethod
from types import TracebackType
from typing import Self

from app.application.projects.ports import (
    EventRepository,
    IndicatorRepository,
    ProjectChangeRepository,
    ProjectRepository,
    ReferenceDataRepository,
)
from app.application.reports.ports import ReportRepository


class UnitOfWork(ABC):
    """Транзакционная граница сценария и точка доступа к репозиториям."""

    @property
    @abstractmethod
    def projects(self) -> ProjectRepository: ...

    @property
    @abstractmethod
    def project_changes(self) -> ProjectChangeRepository: ...

    @property
    @abstractmethod
    def events(self) -> EventRepository: ...

    @property
    @abstractmethod
    def indicators(self) -> IndicatorRepository: ...

    @property
    @abstractmethod
    def reference_data(self) -> ReferenceDataRepository: ...

    @property
    @abstractmethod
    def reports(self) -> ReportRepository: ...

    @abstractmethod
    def commit(self) -> None: ...

    @abstractmethod
    def rollback(self) -> None: ...

    def __enter__(self) -> Self:
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        self.rollback()
