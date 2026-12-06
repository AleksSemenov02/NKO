from alembic.autogenerate import compare_metadata
from alembic.migration import MigrationContext
from sqlalchemy import inspect

from app.datasource.entities import Base


def test_models_and_migrations_have_no_drift(engine):
    """Схема, созданная миграциями, полностью соответствует ORM-моделям."""
    with engine.connect() as conn:
        context = MigrationContext.configure(conn, opts={"compare_type": True})
        assert compare_metadata(context, Base.metadata) == []


def test_all_expected_tables_exist(engine):
    tables = set(inspect(engine).get_table_names())
    assert {
        "projects", "project_change_log", "events", "participants", "attachments",
        "indicators", "reports", "participant_categories", "material_types",
    } <= tables  # fmt: skip
