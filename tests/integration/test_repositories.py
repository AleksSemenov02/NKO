from datetime import date
from decimal import Decimal

import pytest
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

from app.application.projects.dto import (
    ParticipantData,
    UpdateProjectInput,
)
from app.application.reports.dto import BuildReportInput, SubmitReportInput
from app.domain.common.exceptions import (
    EntityNotFoundError,
    ReportAlreadyApprovedError,
    ReportIncompleteError,
)
from app.domain.projects.models import IndicatorType
from app.domain.reports.models import ReportStatus


def read(uow, fn):
    with uow:
        return fn(uow)


# ---------------------------------------------------------------- проекты
def test_project_roundtrip(app, uow):
    p = app.project()
    loaded = read(uow, lambda u: u.projects.get(p.project_id))
    assert loaded == p
    assert read(uow, lambda u: u.projects.get("prj_nope")) is None


def test_update_persists_history_in_order_and_keeps_it(app, uow):
    p = app.project()
    app.update_project.execute(UpdateProjectInput(p.project_id, app.card(name="A", org_size=11)))
    app.clock.advance(minutes=5)
    app.update_project.execute(UpdateProjectInput(p.project_id, app.card(name="B", org_size=11)))

    log = read(uow, lambda u: u.project_changes.list_by_project(p.project_id))
    assert [(c.field_name, c.old_value, c.new_value) for c in log] == [
        ("name", "Помощь семьям", "A"),
        ("org_size", "10", "11"),
        ("name", "A", "B"),
    ]
    assert read(uow, lambda u: u.projects.get(p.project_id)).name == "B"


def test_update_without_changes_leaves_no_history(app, uow):
    p = app.project()
    app.update_project.execute(UpdateProjectInput(p.project_id, app.card()))
    assert read(uow, lambda u: u.project_changes.list_by_project(p.project_id)) == []


def test_project_with_history_cannot_be_deleted(app, engine):
    p = app.project()
    app.update_project.execute(UpdateProjectInput(p.project_id, app.card(name="X")))
    with pytest.raises(IntegrityError), engine.begin() as conn:
        conn.execute(text("DELETE FROM projects WHERE id = :id"), {"id": p.project_id})


def test_failed_scenario_is_rolled_back(app, uow):
    with pytest.raises(EntityNotFoundError):
        app.update_project.execute(UpdateProjectInput("prj_nope", app.card()))
    assert read(uow, lambda u: u.projects.get("prj_nope")) is None


# ------------------------------------------------------------ мероприятия
def test_event_roundtrip_with_participants_and_attachments(app, uow):
    p = app.project()
    e = app.event(
        p.project_id,
        participants=(
            ParticipantData("P-0a1b2c3d", "волонтёр"),
            ParticipantData("P-FFFFFFFF", "благополучатель"),
        ),
    )
    loaded = read(uow, lambda u: u.events.get(e.event_id))
    assert loaded == e and loaded.participant_count == 2
    assert [x.pseudonym for x in loaded.participants] == ["P-0a1b2c3d", "P-ffffffff"]


def test_events_listed_by_project_only(app, uow):
    p1, p2 = app.project(), app.project()
    e1 = app.event(p1.project_id)
    app.event(p2.project_id)
    assert [e.event_id for e in read(uow, lambda u: u.events.list_by_project(p1.project_id))] == [
        e1.event_id
    ]


def test_unknown_reference_value_is_rejected_by_db_even_if_app_checks_are_bypassed(app, uow):
    from app.domain.projects.models import Event, Participant

    p = app.project()
    bad = Event.create(
        event_id="evt_bad",
        project_id=p.project_id,
        title="t",
        event_date=date(2026, 3, 1),
        location=None,
        description=None,
        participants=[Participant("P-0a1b2c3d", "космонавт")],
        attachments=[],
    )
    with pytest.raises(IntegrityError), uow as u:
        u.events.add(bad)
        u.commit()


# ------------------------------------------------------------- показатели
def test_indicator_roundtrip_keeps_decimals_and_null_target(app, uow):
    p = app.project()
    e = app.event(p.project_id)
    a = app.indicator(p.project_id, e.event_id, value=Decimal("5.25"), target_value=None).indicator
    b = app.indicator(
        p.project_id,
        e.event_id,
        indicator_type=IndicatorType.QUALITATIVE,
        value=Decimal("4"),
        target_value=Decimal("5"),
    ).indicator
    loaded = read(uow, lambda u: u.indicators.list_by_project(p.project_id))
    assert loaded == [a, b]
    assert loaded[0].value == Decimal("5.25") and loaded[0].target_value is None


def test_db_rejects_indicator_with_event_of_another_project(app, uow):
    from app.domain.projects.models import Indicator

    p1, p2 = app.project(), app.project()
    foreign = app.event(p2.project_id)
    sneaky = Indicator.create(
        indicator_id="ind_x",
        project_id=p1.project_id,
        event_id=foreign.event_id,
        name="n",
        indicator_type=IndicatorType.QUANTITATIVE,
        value=Decimal(1),
        target_value=None,
        unit="шт",
        period=None,
        created_at=app.clock.now(),
    )
    with pytest.raises(IntegrityError), uow as u:
        u.indicators.add(sneaky)
        u.commit()


@pytest.mark.parametrize(
    "sql",
    [
        "UPDATE projects SET org_size = 51",
        "UPDATE projects SET org_size = 0",
        "UPDATE projects SET fpg_grant_id = 'FPG-2026-1'",
        "UPDATE projects SET end_date = start_date - 1",
        "UPDATE participants SET pseudonym = 'Иванов'",
    ],
)
def test_db_check_constraints(app, engine, sql):
    p = app.project()
    app.event(p.project_id)
    with pytest.raises(IntegrityError), engine.begin() as conn:
        conn.execute(text(sql))


# ----------------------------------------------------------------- отчёты
def full_report(app):
    p = app.project()
    e = app.event(p.project_id)
    app.indicator(
        p.project_id, e.event_id, value=Decimal("3"), target_value=Decimal("10")
    )  # warning
    app.indicator(p.project_id, e.event_id, name="Без цели", target_value=None)  # warning
    r = app.build_report.execute(
        BuildReportInput(p.project_id, date(2026, 1, 1), date(2026, 12, 31))
    )
    return p, r


def test_report_roundtrip_preserves_summary(app, uow):
    _, r = full_report(app)
    loaded = read(uow, lambda u: u.reports.get(r.report_id))
    assert loaded == r
    assert loaded.summary.indicators_total == 2 and len(loaded.summary.warnings) == 2
    assert loaded.status is ReportStatus.DRAFT and loaded.completeness_pct == 100


def test_submit_flow_persists_and_rejects_repeat(app, uow):
    _, r = full_report(app)
    app.submit_report.execute(SubmitReportInput(r.report_id))
    stored = read(uow, lambda u: u.reports.get(r.report_id))
    assert stored.status is ReportStatus.APPROVED and stored.approved_at == app.clock.now()
    with pytest.raises(ReportAlreadyApprovedError):
        app.submit_report.execute(SubmitReportInput(r.report_id))


def test_submit_incomplete_report_keeps_draft(app, uow):
    p = app.project()
    r = app.build_report.execute(
        BuildReportInput(p.project_id, date(2026, 1, 1), date(2026, 12, 31))
    )
    with pytest.raises(ReportIncompleteError):
        app.submit_report.execute(SubmitReportInput(r.report_id))
    assert read(uow, lambda u: u.reports.get(r.report_id)).status is ReportStatus.DRAFT


def test_report_is_snapshot_after_new_data(app, uow):
    p, r = full_report(app)
    e = read(uow, lambda u: u.events.list_by_project(p.project_id))[0]
    app.indicator(p.project_id, e.event_id)
    assert read(uow, lambda u: u.reports.get(r.report_id)).summary.indicators_total == 2


def test_reference_data_lookup(uow):
    with uow as u:
        assert u.reference_data.participant_category_exists("волонтёр")
        assert not u.reference_data.participant_category_exists("космонавт")
        assert u.reference_data.material_type_exists("фото")
        assert not u.reference_data.material_type_exists("неизвестно")
