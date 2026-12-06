from abc import ABC, abstractmethod

from app.domain.reports.models import Report


class ReportRepository(ABC):
    @abstractmethod
    def add(self, report: Report) -> None: ...

    @abstractmethod
    def get(self, report_id: str) -> Report | None: ...

    @abstractmethod
    def get_for_update(self, report_id: str) -> Report | None:
        """Читает отчёт с блокировкой строки до конца транзакции."""

    @abstractmethod
    def update(self, report: Report) -> None: ...
