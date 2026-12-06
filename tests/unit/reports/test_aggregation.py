from datetime import date
from decimal import Decimal

from app.domain.projects.deviation import PercentDeviationCalculator
from app.domain.reports.calculations import PeriodReportAggregator
from tests.unit.factories import make_event, make_indicator

agg = PeriodReportAggregator(PercentDeviationCalculator())


def test_period_bounds_are_inclusive():
    events = [
        make_event(event_id="e1", event_date=date(2026, 3, 1)),
        make_event(event_id="e2", event_date=date(2026, 3, 31)),
        make_event(event_id="e3", event_date=date(2026, 4, 1)),
        make_event(event_id="e0", event_date=date(2026, 2, 28)),
    ]
    inds = [make_indicator(indicator_id=f"i{n}", event_id=n) for n in ("e0", "e1", "e2", "e3")]
    data = agg.select_period(date(2026, 3, 1), date(2026, 3, 31), events, inds)
    assert [e.event_id for e in data.events] == ["e1", "e2"]
    assert [i.event_id for i in data.indicators] == ["e1", "e2"]


def test_summary_counts_targets_and_collects_warnings():
    inds = [
        make_indicator(name="A", value=Decimal("5"), target_value=Decimal("10")),  # -50% warn
        make_indicator(name="B", value=Decimal("9"), target_value=Decimal("10")),  # ok
        make_indicator(name="C", target_value=None),  # no target warn
        make_indicator(name="D", target_value=Decimal("0")),  # bad target warn
    ]
    s = agg.summarize(inds)
    assert s.indicators_total == 4
    assert s.indicators_with_target == 2
    assert len(s.warnings) == 3
    assert s.warnings[0].startswith("A:")
