from collections.abc import Iterable, Sequence
from decimal import Decimal
from typing import Any

from app.domain.common.rounding import round_half_up
from app.domain.reports.calculation_types import (
    CheckTally,
    CompletenessContext,
    CompletenessResult,
)
from app.domain.reports.interfaces import (
    CompletenessCalculator,
    CompletenessRule
)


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
        return (_tally(
            _filled(v) for v in
            (p.name, p.fpg_grant_id, p.start_date, p.end_date)
        ))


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
    """Показатель: name, indicator_type, value, unit, существующий event_id
    этого проекта."""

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
