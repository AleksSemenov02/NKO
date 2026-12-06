from datetime import date
from decimal import Decimal

import pytest

from app.application.projects.dto import (
    AttachmentData,
    ParticipantData,
    UpdateProjectInput,
)
from app.domain.common.exceptions import DomainValidationError, EntityNotFoundError
from app.domain.projects.models import IndicatorType, ProjectStatus


# ---------- create / update project ----------
def test_create_project_returns_id_and_status_and_persists(app):
    p = app.project()
    assert p.project_id.startswith("prj_") and p.status is ProjectStatus.ACTIVE
    assert app.uow.projects.get(p.project_id) is p and app.uow.commits == 1


@pytest.mark.parametrize(
    "bad",
    [
        {"fpg_grant_id": "GRANT-1"},
        {"org_size": 0},
        {"org_size": 51},
        {"start_date": date(2026, 5, 1), "end_date": date(2026, 4, 1)},
        {"name": "  "},
    ],
)
def test_create_project_invalid_data_is_rejected(app, bad):
    with pytest.raises(DomainValidationError):
        app.project(**bad)
    assert not app.uow.projects.items


def test_update_logs_only_changed_fields(app):
    p = app.project()
    app.clock.advance(hours=1)
    app.update_project.execute(
        UpdateProjectInput(p.project_id, app.card(name="Новое имя", org_size=12))
    )
    log = app.uow.project_changes.list_by_project(p.project_id)
    assert {(c.field_name, c.old_value, c.new_value) for c in log} == {
        ("name", "Помощь семьям", "Новое имя"),
        ("org_size", "10", "12"),
    }
    assert all(c.changed_at == app.clock.now() for c in log)


def test_update_without_changes_writes_no_history(app):
    p = app.project()
    app.update_project.execute(UpdateProjectInput(p.project_id, app.card()))
    assert app.uow.project_changes.list_by_project(p.project_id) == []


def test_history_is_cumulative_across_updates(app):
    p = app.project()
    app.update_project.execute(UpdateProjectInput(p.project_id, app.card(name="A")))
    app.update_project.execute(UpdateProjectInput(p.project_id, app.card(name="B")))
    log = app.uow.project_changes.list_by_project(p.project_id)
    assert [(c.old_value, c.new_value) for c in log] == [("Помощь семьям", "A"), ("A", "B")]


def test_update_unknown_project_is_not_found(app):
    with pytest.raises(EntityNotFoundError):
        app.update_project.execute(UpdateProjectInput("prj_x", app.card()))


def test_update_invalid_card_does_not_touch_project_or_history(app):
    p = app.project()
    with pytest.raises(DomainValidationError):
        app.update_project.execute(UpdateProjectInput(p.project_id, app.card(org_size=99)))
    assert p.org_size == 10 and app.uow.project_changes.items == []


# ---------- events ----------
def test_create_event_returns_participant_count(app):
    p = app.project()
    e = app.event(
        p.project_id,
        participants=(
            ParticipantData("P-0a1b2c3d", "волонтёр"),
            ParticipantData("P-FFFFFFFF", "благополучатель"),
        ),
    )
    assert e.participant_count == 2
    assert e.participants[1].pseudonym == "P-ffffffff"


def test_event_unknown_project_is_not_found(app):
    with pytest.raises(EntityNotFoundError):
        app.event("prj_x")


@pytest.mark.parametrize("kw", [{"title": ""}, {"title": "  "}, {"event_date": None}])
def test_event_empty_title_or_date_is_rejected(app, kw):
    p = app.project()
    with pytest.raises(DomainValidationError):
        app.event(p.project_id, **kw)


def test_event_accepts_empty_description(app):
    p = app.project()
    assert app.event(p.project_id, description="").description == ""


def test_event_rejects_real_name_instead_of_pseudonym(app):
    p = app.project()
    with pytest.raises(DomainValidationError):
        app.event(p.project_id, participants=(ParticipantData("Иванов Иван", "волонтёр"),))
    assert not app.uow.events.items


def test_event_rejects_unknown_category_and_material_type(app):
    p = app.project()
    with pytest.raises(DomainValidationError):
        app.event(p.project_id, participants=(ParticipantData("P-0a1b2c3d", "космонавт"),))
    with pytest.raises(DomainValidationError):
        app.event(p.project_id, attachments=(AttachmentData("a", "неизвестно", "https://x"),))


# ---------- indicators ----------
def test_indicator_returns_deviation_and_warning(app):
    p = app.project()
    e = app.event(p.project_id)
    r = app.indicator(p.project_id, e.event_id, value=Decimal("5"), target_value=Decimal("10"))
    assert r.deviation.deviation_pct == Decimal("-50.00")
    assert r.deviation.warning and "ниже" in r.deviation.warning


def test_indicator_without_target_has_null_deviation_and_warning(app):
    p = app.project()
    e = app.event(p.project_id)
    r = app.indicator(p.project_id, e.event_id, target_value=None)
    assert r.deviation.deviation_pct is None and r.deviation.warning


def test_indicator_unknown_project_or_event_is_not_found(app):
    p = app.project()
    e = app.event(p.project_id)
    with pytest.raises(EntityNotFoundError):
        app.indicator("prj_x", e.event_id)
    with pytest.raises(EntityNotFoundError):
        app.indicator(p.project_id, "evt_x")


def test_indicator_with_event_of_another_project_is_not_found(app):
    p1, p2 = app.project(), app.project()
    foreign = app.event(p2.project_id)
    with pytest.raises(EntityNotFoundError):
        app.indicator(p1.project_id, foreign.event_id)


@pytest.mark.parametrize("value,target", [("0", "3"), ("6", "3"), ("3", "6")])
def test_qualitative_indicator_out_of_range_is_rejected(app, value, target):
    p = app.project()
    e = app.event(p.project_id)
    with pytest.raises(DomainValidationError):
        app.indicator(
            p.project_id,
            e.event_id,
            indicator_type=IndicatorType.QUALITATIVE,
            value=Decimal(value),
            target_value=Decimal(target),
        )


def test_qualitative_indicator_in_range_is_accepted(app):
    p = app.project()
    e = app.event(p.project_id)
    r = app.indicator(
        p.project_id,
        e.event_id,
        indicator_type=IndicatorType.QUALITATIVE,
        value=Decimal("4"),
        target_value=Decimal("5"),
    )
    assert r.deviation.deviation_pct == Decimal("-20.00")
