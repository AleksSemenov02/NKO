from sqlalchemy import func, select

from app.datasource.entities import (
    EventRow,
    IndicatorRow,
    MaterialTypeRow,
    ParticipantCategoryRow,
    ProjectRow,
    ReportRow,
)
from app.datasource.reference_seeder import (
    MATERIAL_TYPES,
    PARTICIPANT_CATEGORIES,
    ReferenceDataSeeder,
)
from app.infrastructure.config import Settings
from app.infrastructure.seeding import run_seed
from tests.integration.test_api import EVENT, PROJECT


def counts(session_factory):
    with session_factory() as s:
        return {
            model.__tablename__: s.scalar(select(func.count()).select_from(model))
            for model in (
                ProjectRow, EventRow, IndicatorRow, ReportRow,
                ParticipantCategoryRow, MaterialTypeRow,
            )
        }  # fmt: skip


def test_seed_loads_all_reference_values(session_factory):
    ReferenceDataSeeder(session_factory).seed()
    c = counts(session_factory)
    assert c["participant_categories"] == len(PARTICIPANT_CATEGORIES)
    assert c["material_types"] == len(MATERIAL_TYPES)


def test_seed_is_idempotent(session_factory):
    seeder = ReferenceDataSeeder(session_factory)
    seeder.seed()
    first = counts(session_factory)
    seeder.seed()
    seeder.seed()
    assert counts(session_factory) == first


def test_seed_creates_no_business_data(session_factory):
    ReferenceDataSeeder(session_factory).seed()
    c = counts(session_factory)
    assert (c["projects"], c["events"], c["indicators"], c["reports"]) == (0, 0, 0, 0)


def test_every_seeded_reference_value_is_accepted_by_api(session_factory, client):
    ReferenceDataSeeder(session_factory).seed()
    pid = client.post("/api/v1/projects", json=PROJECT).json()["id"]
    body = {
        **EVENT,
        "participants": [
            {"pseudonym": f"P-{n:08x}", "category": c} for n, c in enumerate(PARTICIPANT_CATEGORIES)
        ],
        "attachments": [
            {"file_name": f"f{n}", "material_type": m, "url": f"https://example.org/{n}"}
            for n, m in enumerate(MATERIAL_TYPES)
        ],
    }
    r = client.post(f"/api/v1/projects/{pid}/events", json=body)
    assert r.status_code == 201
    assert r.json()["participant_count"] == len(PARTICIPANT_CATEGORIES)


def test_run_seed_end_to_end(engine, session_factory):
    url = engine.url
    run_seed(
        Settings(
            postgres_user=url.username,
            postgres_password=url.password,
            postgres_host=url.host,
            postgres_port=url.port,
            postgres_db=url.database,
        )
    )
    c = counts(session_factory)
    assert c["participant_categories"] == len(PARTICIPANT_CATEGORIES)
    assert c["material_types"] == len(MATERIAL_TYPES)
