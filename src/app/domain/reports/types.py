from dataclasses import dataclass

from app.domain.projects.models import Event, Indicator, Project


@dataclass(frozen=True, slots=True)
class CheckTally:
    """Счётчик проверок: сколько пройдено из скольки."""

    passed: int
    total: int

    def __add__(self, other: "CheckTally") -> "CheckTally":
        return CheckTally(self.passed + other.passed, self.total + other.total)


@dataclass(frozen=True, slots=True)
class CompletenessContext:
    """Входные данные для расчёта полноты. events/indicators — уже
    отфильтрованы по периоду."""

    project: Project
    events: tuple[Event, ...]
    indicators: tuple[Indicator, ...]
    project_event_ids: frozenset[str]


@dataclass(frozen=True, slots=True)
class CompletenessResult:
    passed_checks: int
    total_checks: int
    completeness_pct: int


@dataclass(frozen=True, slots=True)
class PeriodData:
    events: tuple[Event, ...]
    indicators: tuple[Indicator, ...]
