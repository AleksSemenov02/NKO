from abc import ABC, abstractmethod
from collections.abc import Sequence
from datetime import date

from app.domain.projects.models import Event, Indicator
from app.domain.reports.calculation_types import (
    CheckTally,
    CompletenessContext,
    CompletenessResult,
    PeriodData,
)
from app.domain.reports.models import Report, ReportSummary


class CompletenessRule(ABC):
    """Одно правило полноты: считает, сколько проверок пройдено среди своих
    объектов."""

    @abstractmethod
    def evaluate(self, context: CompletenessContext) -> CheckTally: ...


class CompletenessCalculator(ABC):
    @abstractmethod
    def calculate(self, context: CompletenessContext) -> CompletenessResult: ...


class ReportAggregator(ABC):
    @abstractmethod
    def select_period(
        self,
        period_start: date,
        period_end: date,
        events: Sequence[Event],
        indicators: Sequence[Indicator],
    ) -> PeriodData:
        """Оставляет мероприятия периода и показатели этих мероприятий."""

    @abstractmethod
    def summarize(self, indicators: Sequence[Indicator]) -> ReportSummary: ...


class SubmitPolicy(ABC):
    @abstractmethod
    def ensure_can_submit(self, report: Report) -> None:
        """Бросает доменное исключение, если утверждать отчёт нельзя."""
