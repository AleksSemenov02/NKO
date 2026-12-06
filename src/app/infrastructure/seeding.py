from app.datasource.reference_seeder import ReferenceDataSeeder
from app.datasource.session import create_db_engine, create_session_factory
from app.infrastructure.config import Settings


def run_seed(settings: Settings) -> None:
    engine = create_db_engine(settings.database_url)
    try:
        ReferenceDataSeeder(create_session_factory(engine)).seed()
    finally:
        engine.dispose()
