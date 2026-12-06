import pytest

from app.domain.common.exceptions import ReportAlreadyApprovedError, ReportIncompleteError
from app.domain.reports.calculations import MinCompletenessSubmitPolicy
from app.domain.reports.models import ReportStatus
from tests.unit.factories import make_report

policy = MinCompletenessSubmitPolicy(90)


@pytest.mark.parametrize("pct", [90, 95, 100])
def test_draft_at_or_above_threshold_can_be_submitted(pct):
    policy.ensure_can_submit(make_report(pct))


@pytest.mark.parametrize("pct", [0, 89])
def test_incomplete_report_is_rejected(pct):
    with pytest.raises(ReportIncompleteError):
        policy.ensure_can_submit(make_report(pct))


def test_repeated_submit_is_conflict_even_if_complete():
    with pytest.raises(ReportAlreadyApprovedError):
        policy.ensure_can_submit(make_report(100, ReportStatus.APPROVED))


def test_approved_check_takes_priority_over_completeness():
    with pytest.raises(ReportAlreadyApprovedError):
        policy.ensure_can_submit(make_report(10, ReportStatus.APPROVED))
