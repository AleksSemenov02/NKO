"""Расчёты отчёта: полнота (completeness), агрегация по периоду, правила утверждения."""

from collections.abc import Iterable, Sequence
from datetime import date
from decimal import Decimal
from typing import Any

from app.domain.common.exceptions import ReportAlreadyApprovedError, ReportIncompleteError
from app.domain.common.rounding import round_half_up
from app.domain.projects.interfaces import DeviationCalculator
from app.domain.projects.models import Event, Indicator
from app.domain.reports.interfaces import (
    CheckTally,
    CompletenessCalculator,
    CompletenessContext,
    CompletenessResult,
    CompletenessRule,
    PeriodData,
    ReportAggregator,
    SubmitPolicy,
)
from app.domain.reports.models import Report, ReportStatus, ReportSummary


def _filled(value: Any) -> bool:
    if value is None:
        return False
    if isinstance(value, str):
        return bool(value.strip())
    return True


def _tally(checks: Iterable[bool]) -> CheckTally:
    results = list(checks)
    return CheckTally(sum(results), len(results))


class ProjectCompletenessRule(CompletenessRule):
    """Проект: name, fpg_grant_id, start_date, end_date."""

    def evaluate(self, context: CompletenessContext) -> CheckTally:
        p = context.project
        return _tally(_filled(v) for v in (p.name, p.fpg_grant_id, p.start_date, p.end_date))


class EventCompletenessRule(CompletenessRule):
    """Мероприятие: title, date, description, ≥1 участник, ≥1 подтверждение."""

    def evaluate(self, context: CompletenessContext) -> CheckTally:
        total = CheckTally(0, 0)
        for e in context.events:
            total += _tally(
                (
                    _filled(e.title),
                    _filled(e.event_date),
                    _filled(e.description),
                    len(e.participants) >= 1,
                    len(e.attachments) >= 1,
                )
            )
        return total


class IndicatorCompletenessRule(CompletenessRule):
    """Показатель: name, indicator_type, value, unit, существующий event_id этого проекта."""

    def evaluate(self, context: CompletenessContext) -> CheckTally:
        total = CheckTally(0, 0)
        for i in context.indicators:
            total += _tally(
                (
                    _filled(i.name),
                    _filled(i.indicator_type),
                    _filled(i.value),
                    _filled(i.unit),
                    i.event_id in context.project_event_ids,
                )
            )
        return total


class RuleBasedCompletenessCalculator(CompletenessCalculator):
    """completeness_pct = round_half_up(100 × пройдено / всего).

    Равен 0, если в периоде нет мероприятий или показателей.
    """

    def __init__(self, rules: Sequence[CompletenessRule]) -> None:
        self._rules = tuple(rules)

    def calculate(self, context: CompletenessContext) -> CompletenessResult:
        tally = CheckTally(0, 0)
        for rule in self._rules:
            tally += rule.evaluate(context)

        if not context.events or not context.indicators or tally.total == 0:
            return CompletenessResult(tally.passed, tally.total, 0)

        pct = round_half_up(Decimal(100) * tally.passed / tally.total)
        return CompletenessResult(tally.passed, tally.total, int(pct))


class PeriodReportAggregator(ReportAggregator):
    """Агрегация по включительному периоду.

    Показатель относится к периоду по дате своего мероприятия.
    """

    def __init__(self, deviation_calculator: DeviationCalculator) -> None:
        self._deviation = deviation_calculator

    def select_period(
        self,
        period_start: date,
        period_end: date,
        events: Sequence[Event],
        indicators: Sequence[Indicator],
    ) -> PeriodData:
        period_events = tuple(e for e in events if period_start <= e.event_date <= period_end)
        event_ids = {e.event_id for e in period_events}
        period_indicators = tuple(i for i in indicators if i.event_id in event_ids)
        return PeriodData(period_events, period_indicators)

    def summarize(self, indicators: Sequence[Indicator]) -> ReportSummary:
        warnings: list[str] = []
        with_target = 0
        for indicator in indicators:
            if indicator.target_value is not None and indicator.target_value != 0:
                with_target += 1
            result = self._deviation.calculate(indicator.value, indicator.target_value)
            if result.warning:
                warnings.append(f"{indicator.name}: {result.warning}")
        return ReportSummary(len(indicators), with_target, tuple(warnings))


class MinCompletenessSubmitPolicy(SubmitPolicy):
    """Утвердить можно только черновик с completeness_pct >= порога."""

    def __init__(self, min_completeness_pct: int = 90) -> None:
        self._min = min_completeness_pct

    def ensure_can_submit(self, report: Report) -> None:
        if report.status is ReportStatus.APPROVED:
            raise ReportAlreadyApprovedError("Отчёт уже утверждён")
        if report.completeness_pct < self._min:
            raise ReportIncompleteError(
                f"Полнота отчёта {report.completeness_pct}% ниже требуемых {self._min}%"
            )
