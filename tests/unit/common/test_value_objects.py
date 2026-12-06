from datetime import date

import pytest

from app.domain.common.exceptions import DomainValidationError
from app.domain.common.value_objects import DateRange


def test_date_range_is_inclusive():
    assert DateRange(date(2026, 1, 1), date(2026, 1, 1)).contains(date(2026, 1, 1))


def test_date_range_end_before_start_is_rejected():
    with pytest.raises(DomainValidationError):
        DateRange(date(2026, 2, 1), date(2026, 1, 1))
