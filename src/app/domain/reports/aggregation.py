from collections.abc import Sequence
from datetime import date

from app.domain.projects.interfaces import DeviationCalculator
from app.domain.projects.models import Event, Indicator
from app.domain.reports.calculation_types import PeriodData
from app.domain.reports.interfaces import ReportAggregator
from app.domain.reports.models import ReportSummary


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
        period_events = tuple(
            e for e in events if period_start <= e.event_date <= period_end
        )
        event_ids = {e.event_id for e in period_events}
        period_indicators = tuple(
            i for i in indicators if i.event_id in event_ids
        )
        return PeriodData(period_events, period_indicators)

    def summarize(self, indicators: Sequence[Indicator]) -> ReportSummary:
        warnings: list[str] = []
        with_target = 0
        for indicator in indicators:
            if (
                indicator.target_value is not None
                and indicator.target_value != 0
            ):
                with_target += 1
            result = self._deviation.calculate(
                indicator.value, indicator.target_value
            )
            if result.warning:
                warnings.append(f"{indicator.name}: {result.warning}")
        return ReportSummary(len(indicators), with_target, tuple(warnings))
