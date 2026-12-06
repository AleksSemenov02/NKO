"""Граничные и «грязные» входные данные: всегда осмысленный 4xx, никогда 500 из хранилища."""

import pytest

from tests.integration.test_api import (
    EVENT,
    PROJECT,
    indicator,
    make_event,
    make_project,
    report,
)


# ----------------------------------------------------------- размеры и символы
@pytest.mark.parametrize(
    "patch",
    [
        {"name": "x" * 256},
        {"fpg_grant_id": "ФПГ-2026-" + "1" * 100},
        {"name": "bad\x00name"},
        {"description": "bad\x00text"},
    ],
)
def test_oversized_or_nul_project_fields_give_422(client, patch):
    assert client.post("/api/v1/projects", json={**PROJECT, **patch}).status_code == 422


def test_boundary_lengths_are_accepted(client):
    assert client.post("/api/v1/projects", json={**PROJECT, "name": "я" * 255}).status_code == 201
    long_text = "длинное описание " * 5000
    assert (
        client.post("/api/v1/projects", json={**PROJECT, "description": long_text}).status_code
        == 201
    )


def test_unicode_and_emoji_are_stored(client):
    pid = make_project(client, name="Проект «Тёплый дом» 🏠")
    eid = make_event(client, pid, title="Встреча 🤝")
    assert eid


@pytest.mark.parametrize(
    "patch",
    [{"title": "x" * 256}, {"location": "x" * 256}, {"title": "a\x00b"}, {"description": "a\x00b"}],
)
def test_event_text_limits(client, patch):
    pid = make_project(client)
    assert client.post(f"/api/v1/projects/{pid}/events", json={**EVENT, **patch}).status_code == 422


@pytest.mark.parametrize(
    "patch",
    [
        {"name": "x" * 256},
        {"unit": "x" * 65},
        {"period": "x" * 65},
        {"value": 10**20},
        {"value": "0.1234567"},
        {"target_value": 10**20},
        {"value": "NaN"},
        {"value": "Infinity"},
        {"name": "a\x00b"},
    ],
)
def test_indicator_limits_give_422(client, patch):
    pid = make_project(client)
    eid = make_event(client, pid)
    r = client.post(f"/api/v1/projects/{pid}/indicators", json=indicator(eid, **patch))
    assert r.status_code == 422


def test_indicator_extreme_but_valid_numbers(client):
    pid = make_project(client)
    eid = make_event(client, pid)
    body = indicator(eid, value="99999999999999.999999", target_value="0.000001")
    r = client.post(f"/api/v1/projects/{pid}/indicators", json=body)
    assert r.status_code == 201 and r.json()["warning"]


def test_negative_values_are_accepted_for_quantitative_indicators(client):
    pid = make_project(client)
    eid = make_event(client, pid)
    r = client.post(
        f"/api/v1/projects/{pid}/indicators", json=indicator(eid, value=-5, target_value=10)
    )
    assert r.status_code == 201 and r.json()["deviation_pct"] == -150.0


@pytest.mark.parametrize("value,target", [(1, 1), (5, 5), (1, 5), (5, 1)])
def test_qualitative_boundaries_are_inclusive(client, value, target):
    pid = make_project(client)
    eid = make_event(client, pid)
    body = indicator(eid, indicator_type="качественный", value=value, target_value=target)
    assert client.post(f"/api/v1/projects/{pid}/indicators", json=body).status_code == 201


# ------------------------------------------------------------------ id в пути
@pytest.mark.parametrize(
    "path",
    [
        "/api/v1/projects/prj_nope/history",
        "/api/v1/projects/' OR '1'='1/history",
        "/api/v1/projects/1;DROP TABLE projects/history",
        "/api/v1/projects/" + "x" * 33 + "/history",
    ],
)
def test_unknown_ids_give_404_not_500(client, path):
    assert client.get(path).status_code == 404


@pytest.mark.parametrize(
    "path", ["/api/v1/projects/%00/history", "/api/v1/projects/" + "x" * 201 + "/history"]
)
def test_malformed_ids_give_422_not_500(client, path):
    assert client.get(path).status_code == 422


def test_sql_injection_in_body_ids_is_harmless(client):
    pid = make_project(client)
    body = indicator("evt' OR '1'='1")
    assert client.post(f"/api/v1/projects/{pid}/indicators", json=body).status_code == 404
    assert report(client, "x' OR '1'='1").status_code == 404
    assert client.get(f"/api/v1/projects/{pid}/history").status_code == 200  # таблицы целы


# --------------------------------------------------------------- прочий ввод
@pytest.mark.parametrize("raw", ["", "{", "[]", "null", '"строка"'])
def test_malformed_json_bodies_give_422(client, raw):
    r = client.post(
        "/api/v1/projects", content=raw.encode(), headers={"Content-Type": "application/json"}
    )
    assert r.status_code == 422


def test_impossible_dates_give_422(client):
    assert (
        client.post("/api/v1/projects", json={**PROJECT, "start_date": "2026-02-30"}).status_code
        == 422
    )
    pid = make_project(client)
    assert (
        client.post(
            f"/api/v1/projects/{pid}/events", json={**EVENT, "date": "2026-13-01"}
        ).status_code
        == 422
    )


def test_put_logs_transitions_to_and_from_null(client):
    pid = make_project(client, description=None)
    client.put(f"/api/v1/projects/{pid}", json={**PROJECT, "description": "Появилось"})
    client.put(f"/api/v1/projects/{pid}", json={**PROJECT, "description": None})
    log = client.get(f"/api/v1/projects/{pid}/history").json()
    assert [(h["old_value"], h["new_value"]) for h in log] == [
        (None, "Появилось"),
        ("Появилось", None),
    ]


def test_put_logs_date_and_org_size_changes_as_text(client):
    pid = make_project(client)
    changed = {**PROJECT, "end_date": "2027-06-30", "org_size": 50}
    assert client.put(f"/api/v1/projects/{pid}", json=changed).status_code == 200
    log = {
        h["field"]: (h["old_value"], h["new_value"])
        for h in client.get(f"/api/v1/projects/{pid}/history").json()
    }
    assert log == {"end_date": ("2026-12-31", "2027-06-30"), "org_size": ("10", "50")}


def test_rejected_personal_data_leaves_no_trace_in_db(client, engine):
    from sqlalchemy import text

    pid = make_project(client)
    secret = "Иванов Иван Иванович"
    person = {"pseudonym": "P-0a1b2c3d", "category": "волонтёр", "full_name": secret}
    r = client.post(f"/api/v1/projects/{pid}/events", json={**EVENT, "participants": [person]})
    assert r.status_code == 422
    r = client.post(
        f"/api/v1/projects/{pid}/events",
        json={**EVENT, "participants": [{"pseudonym": secret, "category": "волонтёр"}]},
    )
    assert r.status_code == 422
    with engine.connect() as conn:
        assert conn.execute(text("SELECT count(*) FROM events")).scalar() == 0
        assert conn.execute(text("SELECT count(*) FROM participants")).scalar() == 0


# --------------------------------------------- граница 90%: округление и submit
def _event_ids(client, pid, empty_descriptions, total):
    ids = []
    for n in range(total):
        desc = "" if n < empty_descriptions else "Описание"
        ids.append(make_event(client, pid, description=desc))
    return ids


def test_rounding_up_to_90_allows_submit(client):
    # проект 4 + 4 мероприятия × 5 + показатель 5 = 29 проверок; 3 пустых описания -> 26/29 = 89.66%
    pid = make_project(client)
    ids = _event_ids(client, pid, empty_descriptions=3, total=4)
    client.post(f"/api/v1/projects/{pid}/indicators", json=indicator(ids[0], value=9))
    rep = report(client, pid).json()
    assert rep["completeness_pct"] == 90
    assert client.post(f"/api/v1/reports/{rep['id']}/submit").status_code == 200


def test_rounding_down_to_89_blocks_submit(client):
    # 4 + 2 × 5 + 5 = 19 проверок; 2 пустых описания -> 17/19 = 89.47%
    pid = make_project(client)
    ids = _event_ids(client, pid, empty_descriptions=2, total=2)
    client.post(f"/api/v1/projects/{pid}/indicators", json=indicator(ids[0], value=9))
    rep = report(client, pid).json()
    assert rep["completeness_pct"] == 89
    assert client.post(f"/api/v1/reports/{rep['id']}/submit").status_code == 400


def test_event_without_participants_lowers_completeness(client):
    pid = make_project(client)
    eid = make_event(client, pid, participants=[])
    client.post(f"/api/v1/projects/{pid}/indicators", json=indicator(eid))
    assert report(client, pid).json()["completeness_pct"] == 93  # 13/14
