from decimal import Decimal

import pytest

from app.domain.projects.deviation import PercentDeviationCalculator

calc = PercentDeviationCalculator()
D = Decimal


def test_below_target_more_than_30_gives_warning():
    r = calc.calculate(D("5"), D("10"))
    assert r.deviation_pct == D("-50.00")
    assert r.warning == "Фактическое значение ниже целевого более чем на 30%"


def test_above_target_more_than_30_gives_warning():
    r = calc.calculate(D("20"), D("10"))
    assert r.deviation_pct == D("100.00")
    assert "выше" in r.warning


@pytest.mark.parametrize("value", ["7", "13"])
def test_exactly_30_percent_has_no_warning(value):
    assert calc.calculate(D(value), D("10")).warning is None


def test_small_deviation_has_no_warning():
    r = calc.calculate(D("9"), D("10"))
    assert r.deviation_pct == D("-10.00") and r.warning is None


def test_rounded_to_two_places_half_up():
    assert calc.calculate(D("1.005"), D("1")).deviation_pct == D("0.50")
    assert calc.calculate(D("2"), D("3")).deviation_pct == D("-33.33")


@pytest.mark.parametrize("target", [None, D("0")])
def test_missing_or_zero_target_gives_null_and_warning(target):
    r = calc.calculate(D("5"), target)
    assert r.deviation_pct is None and r.warning
