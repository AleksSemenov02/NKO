from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session, sessionmaker

from app.application.common.ports import Seeder
from app.datasource.entities import MaterialTypeRow, ParticipantCategoryRow

PARTICIPANT_CATEGORIES = (
    "благополучатель",
    "волонтёр",
    "сотрудник",
    "партнёр",
    "эксперт",
)
MATERIAL_TYPES = (
    "фото",
    "видео",
    "список участников",
    "акт",
    "отзыв",
    "публикация в СМИ",
)


class ReferenceDataSeeder(Seeder):
    """Справочники для валидации category и material_type."""

    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._session_factory = session_factory

    def seed(self) -> None:
        with self._session_factory.begin() as session:
            for table, names in (
                (ParticipantCategoryRow, PARTICIPANT_CATEGORIES),
                (MaterialTypeRow, MATERIAL_TYPES),
            ):
                session.execute(
                    insert(table).values([{"name": n} for n in names]).on_conflict_do_nothing()
                )
