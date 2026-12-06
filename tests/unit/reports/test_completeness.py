import pytest

from app.domain.reports.calculations import (
    EventCompletenessRule,
    IndicatorCompletenessRule,
    ProjectCompletenessRule,
    RuleBasedCompletenessCalculator,
)
from app.domain.reports.interfaces import CompletenessContext
from tests.unit.factories import make_event, make_indicator, make_project

calc = RuleBasedCompletenessCalculator(
    [ProjectCompletenessRule(), EventCompletenessRule(), IndicatorCompletenessRule()]
)


def ctx(events, indicators, project=None, event_ids=None):
    return CompletenessContext(
        project=project or make_project(),
        events=tuple(events),
        indicators=tuple(indicators),
        project_event_ids=frozenset(
            event_ids if event_ids is not None else {e.event_id for e in events}
        ),
    )


def test_fully_filled_is_100_with_14_checks():
    r = calc.calculate(ctx([make_event()], [make_indicator()]))
    assert (r.passed_checks, r.total_checks, r.completeness_pct) == (14, 14, 100)


def test_empty_event_description_lowers_pct():
    r = calc.calculate(ctx([make_event(description="")], [make_indicator()]))
    assert (r.passed_checks, r.total_checks) == (13, 14)
    assert r.completeness_pct == 93  # 92.857 -> 93


def test_event_without_participants_and_attachments():
    r = calc.calculate(ctx([make_event(participants=[], attachments=[])], [make_indicator()]))
    assert r.passed_checks == 12


def test_unknown_event_id_fails_indicator_check():
    r = calc.calculate(ctx([make_event()], [make_indicator(event_id="evt_x")], event_ids={"evt_1"}))
    assert r.passed_checks == 13


def test_blank_project_name_fails_check():
    r = calc.calculate(ctx([make_event()], [make_indicator()], project=make_project(name=" ")))
    assert r.passed_checks == 13


@pytest.mark.parametrize("events,indicators", [([], [make_indicator()]), ([make_event()], [])])
def test_no_events_or_no_indicators_gives_zero(events, indicators):
    assert calc.calculate(ctx(events, indicators)).completeness_pct == 0


def test_rounding_is_half_up_not_bankers():
    # 1 событие (5 проверок) + проект (4) + 1 показатель (5) = 14; 0.5 не получить,
    # проверяем напрямую: 100*1/8 = 12.5 -> 13 (банковское дало бы 12)
    from app.domain.reports.interfaces import CheckTally, CompletenessRule

    class Fixed(CompletenessRule):
        def evaluate(self, context):
            return CheckTally(1, 8)

    calculator = RuleBasedCompletenessCalculator([Fixed()])
    r = calculator.calculate(ctx([make_event()], [make_indicator()]))
    assert r.completeness_pct == 13
