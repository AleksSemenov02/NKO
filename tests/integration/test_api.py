"""Сквозные тесты HTTP API на реальной БД: коды ответов и форматы из ТЗ."""

import pytest

PROJECT = {
    "name": "Помощь семьям",
    "fpg_grant_id": "ФПГ-2026-123456",
    "start_date": "2026-01-01",
    "end_date": "2026-12-31",
    "org_size": 10,
    "description": "Описание",
}
EVENT = {
    "title": "Консультация",
    "date": "2026-03-10",
    "location": "Москва",
    "description": "Описание",
    "participants": [{"pseudonym": "P-0a1b2c3d", "category": "волонтёр"}],
    "attachments": [
        {"file_name": "list.pdf", "material_type": "список участников", "url": "https://x/l.pdf"}
    ],
}


def indicator(event_id, **kw):
    body = {
        "name": "Количество консультаций",
        "indicator_type": "количественный",
        "value": 5,
        "target_value": 10,
        "unit": "шт",
        "period": "месяц",
        "event_id": event_id,
    }
    return {**body, **kw}


def make_project(client, **kw):
    r = client.post("/api/v1/projects", json={**PROJECT, **kw})
    assert r.status_code == 201, r.text
    return r.json()["id"]


def make_event(client, project_id, **kw):
    r = client.post(f"/api/v1/projects/{project_id}/events", json={**EVENT, **kw})
    assert r.status_code == 201, r.text
    return r.json()["id"]


def report(client, project_id, start="2026-01-01", end="2026-12-31"):
    return client.post(
        "/api/v1/reports",
        json={"project_id": project_id, "period_start": start, "period_end": end},
    )


def complete_project(client):
    pid = make_project(client)
    eid = make_event(client, pid)
    r = client.post(f"/api/v1/projects/{pid}/indicators", json=indicator(eid, value=9))
    assert r.status_code == 201
    return pid, eid


def test_health_and_openapi(client):
    assert client.get("/health").json() == {"status": "ok"}
    paths = client.get("/openapi.json").json()["paths"]
    assert "/api/v1/reports/{report_id}/submit" in paths


# ------------------------------------------------------------------ проекты
def test_create_project_returns_id_and_status(client):
    r = client.post("/api/v1/projects", json=PROJECT)
    assert r.status_code == 201
    assert r.json()["id"].startswith("prj_") and r.json()["status"] == "активный"


@pytest.mark.parametrize(
    "patch",
    [
        {"fpg_grant_id": "GRANT-2026-1"},
        {"fpg_grant_id": "ФПГ-26-1"},
        {"org_size": 0},
        {"org_size": 51},
        {"start_date": "2026-05-01", "end_date": "2026-04-01"},
        {"name": ""},
        {"start_date": "не дата"},
    ],
)
def test_create_project_validation_gives_422(client, patch):
    assert client.post("/api/v1/projects", json={**PROJECT, **patch}).status_code == 422


def test_create_project_missing_field_gives_422(client):
    body = {k: v for k, v in PROJECT.items() if k != "fpg_grant_id"}
    assert client.post("/api/v1/projects", json=body).status_code == 422


def test_org_size_boundaries_are_valid(client):
    make_project(client, org_size=1)
    make_project(client, org_size=50)


def test_put_updates_and_logs_history(client):
    pid = make_project(client)
    r = client.put(f"/api/v1/projects/{pid}", json={**PROJECT, "name": "Новое", "org_size": 20})
    assert r.status_code == 200 and r.json()["name"] == "Новое"

    history = client.get(f"/api/v1/projects/{pid}/history").json()
    assert {(h["field"], h["old_value"], h["new_value"]) for h in history} == {
        ("name", "Помощь семьям", "Новое"),
        ("org_size", "10", "20"),
    }
    assert all(h["changed_at"] for h in history)

    client.put(f"/api/v1/projects/{pid}", json={**PROJECT, "name": "Ещё"})
    assert len(client.get(f"/api/v1/projects/{pid}/history").json()) == 4  # журнал накопительный


def test_put_without_changes_writes_nothing(client):
    pid = make_project(client)
    assert client.put(f"/api/v1/projects/{pid}", json=PROJECT).status_code == 200
    assert client.get(f"/api/v1/projects/{pid}/history").json() == []


def test_put_unknown_project_404_and_invalid_body_422(client):
    assert client.put("/api/v1/projects/prj_nope", json=PROJECT).status_code == 404
    pid = make_project(client)
    assert (
        client.put(f"/api/v1/projects/{pid}", json={**PROJECT, "org_size": 99}).status_code == 422
    )
    assert client.get("/api/v1/projects/prj_nope/history").status_code == 404


# ------------------------------------------------------------- мероприятия
def test_create_event_returns_id_and_participant_count(client):
    pid = make_project(client)
    two = [
        {"pseudonym": "P-0a1b2c3d", "category": "волонтёр"},
        {"pseudonym": "P-FFFFFFFF", "category": "благополучатель"},
    ]
    r = client.post(f"/api/v1/projects/{pid}/events", json={**EVENT, "participants": two})
    assert r.status_code == 201
    assert r.json()["id"].startswith("evt_") and r.json()["participant_count"] == 2


def test_event_unknown_project_404(client):
    assert client.post("/api/v1/projects/prj_nope/events", json=EVENT).status_code == 404


@pytest.mark.parametrize(
    "patch",
    [
        {"title": ""},
        {"title": "   "},
        {"date": ""},
        {"date": None},
        {"date": "31.02.2026"},
        {"participants": [{"pseudonym": "Иванов Иван", "category": "волонтёр"}]},
        {"participants": [{"pseudonym": "P-123", "category": "волонтёр"}]},
        {"participants": [{"pseudonym": "P-0a1b2c3d", "category": "космонавт"}]},
        {"attachments": [{"file_name": "a", "material_type": "неизвестно", "url": "https://x"}]},
    ],
)
def test_event_validation_gives_422(client, patch):
    pid = make_project(client)
    r = client.post(f"/api/v1/projects/{pid}/events", json={**EVENT, **patch})
    assert r.status_code == 422


def test_event_rejects_real_names_in_any_form(client):
    pid = make_project(client)
    for extra in ({"full_name": "Иванов Иван"}, {"fio": "Петров"}):
        body = {
            **EVENT,
            "participants": [{"pseudonym": "P-0a1b2c3d", "category": "волонтёр", **extra}],
        }
        assert client.post(f"/api/v1/projects/{pid}/events", json=body).status_code == 422


def test_event_with_empty_description_is_accepted(client):
    pid = make_project(client)
    make_event(client, pid, description="")
    make_event(client, pid, description=None)


# -------------------------------------------------------------- показатели
def test_indicator_response_matches_spec_format(client):
    pid = make_project(client)
    eid = make_event(client, pid)
    r = client.post(f"/api/v1/projects/{pid}/indicators", json=indicator(eid))
    assert r.status_code == 201
    body = r.json()
    assert body.pop("id").startswith("ind_")
    assert body == {
        "name": "Количество консультаций",
        "indicator_type": "количественный",
        "value": 5.0,
        "target_value": 10.0,
        "unit": "шт",
        "period": "месяц",
        "deviation_pct": -50.0,
        "warning": "Фактическое значение ниже целевого более чем на 30%",
    }


def test_indicator_without_warning_within_30_percent(client):
    pid = make_project(client)
    eid = make_event(client, pid)
    body = client.post(f"/api/v1/projects/{pid}/indicators", json=indicator(eid, value=13)).json()
    assert body["deviation_pct"] == 30.0 and body["warning"] is None


@pytest.mark.parametrize("target", [None, 0])
def test_indicator_without_valid_target_has_null_deviation_and_warning(client, target):
    pid = make_project(client)
    eid = make_event(client, pid)
    body = client.post(
        f"/api/v1/projects/{pid}/indicators", json=indicator(eid, target_value=target)
    ).json()
    assert body["deviation_pct"] is None and body["warning"]


def test_indicator_404_for_unknown_project_unknown_event_and_foreign_event(client):
    p1, p2 = make_project(client), make_project(client)
    foreign = make_event(client, p2)
    url = f"/api/v1/projects/{p1}/indicators"
    assert client.post(url, json=indicator(foreign)).status_code == 404
    assert client.post(url, json=indicator("evt_nope")).status_code == 404
    assert (
        client.post("/api/v1/projects/prj_nope/indicators", json=indicator(foreign)).status_code
        == 404
    )


def test_indicator_requires_event_id(client):
    pid = make_project(client)
    body = indicator("x")
    del body["event_id"]
    assert client.post(f"/api/v1/projects/{pid}/indicators", json=body).status_code == 422


@pytest.mark.parametrize("patch", [{"value": 0}, {"value": 6}, {"target_value": 7}])
def test_qualitative_indicator_out_of_range_gives_422(client, patch):
    pid = make_project(client)
    eid = make_event(client, pid)
    fields = {"value": 3, "target_value": 4, **patch}
    body = indicator(eid, indicator_type="качественный", **fields)
    assert client.post(f"/api/v1/projects/{pid}/indicators", json=body).status_code == 422


def test_qualitative_indicator_in_range_ok(client):
    pid = make_project(client)
    eid = make_event(client, pid)
    body = indicator(eid, indicator_type="качественный", value=4, target_value=5, unit="балл")
    r = client.post(f"/api/v1/projects/{pid}/indicators", json=body)
    assert r.status_code == 201 and r.json()["deviation_pct"] == -20.0


def test_unknown_indicator_type_gives_422(client):
    pid = make_project(client)
    eid = make_event(client, pid)
    body = indicator(eid, indicator_type="смешанный")
    assert client.post(f"/api/v1/projects/{pid}/indicators", json=body).status_code == 422


# ------------------------------------------------------------------ отчёты
def test_report_for_complete_project(client):
    pid, _ = complete_project(client)
    r = report(client, pid)
    assert r.status_code == 201
    body = r.json()
    assert body["id"].startswith("rpt_") and body["status"] == "черновик"
    assert body["completeness_pct"] == 100
    assert body["summary"] == {"indicators_total": 1, "indicators_with_target": 1, "warnings": []}


def test_report_summary_lists_warnings(client):
    pid, eid = complete_project(client)
    client.post(f"/api/v1/projects/{pid}/indicators", json=indicator(eid, target_value=None))
    client.post(f"/api/v1/projects/{pid}/indicators", json=indicator(eid, value=1))
    s = report(client, pid).json()["summary"]
    assert s["indicators_total"] == 3 and s["indicators_with_target"] == 2
    assert len(s["warnings"]) == 2


def test_report_period_is_inclusive(client):
    pid = make_project(client)
    inside = make_event(client, pid, date="2026-03-31")
    outside = make_event(client, pid, date="2026-04-01")
    for eid in (inside, outside):
        client.post(f"/api/v1/projects/{pid}/indicators", json=indicator(eid))
    body = report(client, pid, "2026-03-01", "2026-03-31").json()
    assert body["summary"]["indicators_total"] == 1
    assert (
        report(client, pid, "2026-03-31", "2026-04-01").json()["summary"]["indicators_total"] == 2
    )


def test_report_without_events_or_indicators_has_zero_completeness(client):
    pid = make_project(client)
    assert report(client, pid).json()["completeness_pct"] == 0
    make_event(client, pid)
    assert report(client, pid).json()["completeness_pct"] == 0


def test_report_empty_event_description_counts_in_completeness(client):
    pid = make_project(client)
    eid = make_event(client, pid, description="")
    client.post(f"/api/v1/projects/{pid}/indicators", json=indicator(eid))
    assert report(client, pid).json()["completeness_pct"] == 93


def test_report_errors(client):
    assert report(client, "prj_nope").status_code == 404
    pid = make_project(client)
    assert report(client, pid, "2026-05-01", "2026-04-01").status_code == 422
    assert client.post("/api/v1/reports", json={"project_id": pid}).status_code == 422


# ------------------------------------------------------------------ submit
def test_submit_approves_and_repeat_gives_409(client):
    pid, _ = complete_project(client)
    rid = report(client, pid).json()["id"]
    r = client.post(f"/api/v1/reports/{rid}/submit")
    assert r.status_code == 200
    assert r.json()["status"] == "утверждён" and r.json()["approved_at"]
    assert client.post(f"/api/v1/reports/{rid}/submit").status_code == 409


def test_submit_incomplete_report_gives_400_and_stays_draft(client):
    pid = make_project(client)
    rid = report(client, pid).json()["id"]  # 0%
    assert client.post(f"/api/v1/reports/{rid}/submit").status_code == 400
    # отчёт остался черновиком: повторная попытка снова 400, а не 409
    assert client.post(f"/api/v1/reports/{rid}/submit").status_code == 400


def test_submit_unknown_report_gives_404(client):
    assert client.post("/api/v1/reports/rpt_nope/submit").status_code == 404


def test_error_body_has_readable_detail(client):
    r = client.post("/api/v1/reports/rpt_nope/submit")
    assert r.json() == {"detail": "Отчёт rpt_nope не найден"}
