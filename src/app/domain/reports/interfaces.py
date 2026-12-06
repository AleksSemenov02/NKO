from abc import ABC, abstractmethod
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date

from app.domain.projects.models import Event, Indicator, Project
from app.domain.reports.models import Report, ReportSummary


@dataclass(frozen=True, slots=True)
class CheckTally:
    """Счётчик проверок: сколько пройдено из скольких."""

    passed: int
    total: int

    def __add__(self, other: "CheckTally") -> "CheckTally":
        return CheckTally(self.passed + other.passed, self.total + other.total)


@dataclass(frozen=True, slots=True)
class CompletenessContext:
    """Входные данные для расчёта полноты. events/indicators — уже отфильтрованы по периоду."""

    project: Project
    events: tuple[Event, ...]
    indicators: tuple[Indicator, ...]
    project_event_ids: frozenset[str]  # все мероприятия проекта (не только периода)


@dataclass(frozen=True, slots=True)
class CompletenessResult:
    passed_checks: int
    total_checks: int
    completeness_pct: int


@dataclass(frozen=True, slots=True)
class PeriodData:
    events: tuple[Event, ...]
    indicators: tuple[Indicator, ...]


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
