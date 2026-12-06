"""Интеграционные тесты на реальном PostgreSQL.

БД берётся из TEST_DATABASE_URL (по умолчанию локальная nko_test); если она недоступна,
тесты пропускаются. Схема создаётся через Alembic — так проверяются и сами миграции.
"""

import os
from collections.abc import Iterator
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import Engine, create_engine, text
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session, sessionmaker

from app.datasource.entities import Base, MaterialTypeRow, ParticipantCategoryRow
from app.datasource.session import create_db_engine, create_session_factory
from app.datasource.unit_of_work import SqlAlchemyUnitOfWork
from tests.unit.application.conftest import App

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_URL = "postgresql+psycopg://nko:nko_password@localhost:5432/nko_test"


def _ensure_database(url: str) -> None:
    """Создаёт тестовую БД, если сервер доступен, а самой БД ещё нет."""
    target = make_url(url)
    admin = create_engine(target.set(database="postgres"), isolation_level="AUTOCOMMIT")
    try:
        with admin.connect() as conn:
            exists = conn.execute(
                text("SELECT 1 FROM pg_database WHERE datname = :n"), {"n": target.database}
            ).scalar()
            if not exists:
                conn.execute(text(f'CREATE DATABASE "{target.database}"'))
    finally:
        admin.dispose()


@pytest.fixture(scope="session")
def engine() -> Iterator[Engine]:
    url = os.environ.get("TEST_DATABASE_URL", DEFAULT_URL)
    try:
        _ensure_database(url)
        engine = create_db_engine(url)
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
    except Exception as exc:  # noqa: BLE001
        pytest.skip(f"PostgreSQL недоступен ({type(exc).__name__}), тесты пропущены")

    os.environ["ALEMBIC_DATABASE_URL"] = url
    cfg = Config(str(ROOT / "alembic.ini"))
    cfg.set_main_option("script_location", str(ROOT / "migrations"))
    command.downgrade(cfg, "base")
    command.upgrade(cfg, "head")
    yield engine
    engine.dispose()


@pytest.fixture(scope="session")
def session_factory(engine: Engine) -> sessionmaker[Session]:
    return create_session_factory(engine)


@pytest.fixture(autouse=True)
def clean_db(engine: Engine, session_factory: sessionmaker[Session]) -> None:
    """Перед каждым тестом: пустые таблицы + справочники."""
    tables = ", ".join(f'"{t.name}"' for t in Base.metadata.sorted_tables)
    with engine.begin() as conn:
        conn.execute(text(f"TRUNCATE {tables} RESTART IDENTITY CASCADE"))
    with session_factory.begin() as session:
        session.add_all(
            ParticipantCategoryRow(name=n) for n in ("волонтёр", "благополучатель", "сотрудник")
        )
        session.add_all(MaterialTypeRow(name=n) for n in ("фото", "список участников", "акт"))


@pytest.fixture
def uow(session_factory: sessionmaker[Session]) -> SqlAlchemyUnitOfWork:
    return SqlAlchemyUnitOfWork(session_factory)


@pytest.fixture
def app(uow: SqlAlchemyUnitOfWork) -> App:
    return App(uow)


@pytest.fixture
def client(session_factory: sessionmaker[Session]) -> Iterator[TestClient]:
    from app.infrastructure.config import Settings
    from app.infrastructure.container import Container
    from app.main import create_app

    with TestClient(create_app(Container(Settings(), session_factory))) as c:
        yield c
