from datetime import date

import pytest

from app.application.reports.dto import BuildReportInput, SubmitReportInput
from app.domain.common.exceptions import (
    DomainValidationError,
    EntityNotFoundError,
    ReportAlreadyApprovedError,
    ReportIncompleteError,
)
from app.domain.reports.models import ReportStatus


def build(app, project_id, start=date(2026, 1, 1), end=date(2026, 12, 31)):
    return app.build_report.execute(BuildReportInput(project_id, start, end))


def full_project(app):
    p = app.project()
    e = app.event(p.project_id)
    app.indicator(p.project_id, e.event_id)
    return p, e


def test_complete_data_gives_draft_with_100_pct(app):
    p, _ = full_project(app)
    r = build(app, p.project_id)
    assert r.status is ReportStatus.DRAFT and r.completeness_pct == 100
    assert r.summary.indicators_total == 1 and r.summary.indicators_with_target == 1
    assert r.summary.warnings == ()


def test_summary_collects_warnings(app):
    p, e = full_project(app)
    app.indicator(p.project_id, e.event_id, name="Без цели", target_value=None)
    app.indicator(
        p.project_id,
        e.event_id,
        name="Мало",
        value=app.indicator_input(p.project_id, e.event_id).value / 3,
    )
    r = build(app, p.project_id)
    assert r.summary.indicators_total == 3 and r.summary.indicators_with_target == 2
    assert len(r.summary.warnings) == 2


def test_period_is_inclusive_and_filters_events(app):
    p = app.project()
    e_in = app.event(p.project_id, event_date=date(2026, 3, 31))
    e_out = app.event(p.project_id, event_date=date(2026, 4, 1))
    app.indicator(p.project_id, e_in.event_id)
    app.indicator(p.project_id, e_out.event_id)
    r = build(app, p.project_id, date(2026, 3, 1), date(2026, 3, 31))
    assert r.summary.indicators_total == 1


def test_no_events_or_no_indicators_gives_zero(app):
    p = app.project()
    assert build(app, p.project_id).completeness_pct == 0
    app.event(p.project_id)
    assert build(app, p.project_id).completeness_pct == 0


def test_empty_event_description_reduces_completeness(app):
    p = app.project()
    e = app.event(p.project_id, description="")
    app.indicator(p.project_id, e.event_id)
    assert build(app, p.project_id).completeness_pct == 93


def test_report_is_snapshot_not_recalculated(app):
    p, e = full_project(app)
    r = build(app, p.project_id)
    app.indicator(p.project_id, e.event_id, target_value=None)
    assert app.uow.reports.get(r.report_id).summary.indicators_total == 1


def test_invalid_period_is_rejected(app):
    p, _ = full_project(app)
    with pytest.raises(DomainValidationError):
        build(app, p.project_id, date(2026, 5, 1), date(2026, 4, 1))


def test_report_for_unknown_project_is_not_found(app):
    with pytest.raises(EntityNotFoundError):
        build(app, "prj_x")


# ---------- submit ----------
def test_submit_approves_complete_report(app):
    p, _ = full_project(app)
    r = build(app, p.project_id)
    done = app.submit_report.execute(SubmitReportInput(r.report_id))
    assert done.status is ReportStatus.APPROVED and done.approved_at == app.clock.now()


def test_submit_incomplete_report_is_rejected_and_stays_draft(app):
    p = app.project()
    r = build(app, p.project_id)  # 0%
    with pytest.raises(ReportIncompleteError):
        app.submit_report.execute(SubmitReportInput(r.report_id))
    assert app.uow.reports.get(r.report_id).status is ReportStatus.DRAFT


def test_repeated_submit_is_conflict(app):
    p, _ = full_project(app)
    r = build(app, p.project_id)
    app.submit_report.execute(SubmitReportInput(r.report_id))
    with pytest.raises(ReportAlreadyApprovedError):
        app.submit_report.execute(SubmitReportInput(r.report_id))


def test_submit_unknown_report_is_not_found(app):
    with pytest.raises(EntityNotFoundError):
        app.submit_report.execute(SubmitReportInput("rpt_x"))
