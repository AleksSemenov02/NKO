from sqlalchemy import select
from sqlalchemy.orm import Session

from app.application.projects.ports import (
    EventRepository, IndicatorRepository, ProjectChangeRepository,
    ProjectRepository, ReferenceDataRepository
)
from app.datasource.entities import (
    EventRow, IndicatorRow, MaterialTypeRow, ParticipantCategoryRow,
    ProjectChangeRow, ProjectRow
)
from app.datasource.projects.mappers import (
    EventMapper, IndicatorMapper, ProjectChangeMapper,
    ProjectMapper
)
from app.domain.common.exceptions import EntityNotFoundError
from app.domain.projects.models import (
    Event, Indicator, Project, ProjectChange
)


class SqlAlchemyProjectRepository(ProjectRepository):
    def __init__(self, session: Session) -> None:
        self._session = session

    def add(self, project: Project) -> None:
        self._session.add(ProjectMapper.to_row(project))

    def get(self, project_id: str) -> Project | None:
        row = self._session.get(ProjectRow, project_id)
        return None if row is None else ProjectMapper.to_domain(row)

    def get_for_update(self, project_id: str) -> Project | None:
        row = self._session.get(ProjectRow, project_id, with_for_update=True)
        return None if row is None else ProjectMapper.to_domain(row)

    def update(self, project: Project) -> None:
        row = self._session.get(ProjectRow, project.project_id)
        if row is None:
            raise EntityNotFoundError(f"Проект {project.project_id} не найден")
        ProjectMapper.copy_to_row(project, row)


class SqlAlchemyProjectChangeRepository(ProjectChangeRepository):
    def __init__(self, session: Session) -> None:
        self._session = session

    def add_many(self, changes: list[ProjectChange]) -> None:
        self._session.add_all(ProjectChangeMapper.to_row(c) for c in changes)

    def list_by_project(self, project_id: str) -> list[ProjectChange]:
        rows = self._session.scalars(
            select(ProjectChangeRow)
            .where(ProjectChangeRow.project_id == project_id)
            .order_by(ProjectChangeRow.change_id)
        )
        return [ProjectChangeMapper.to_domain(r) for r in rows]


class SqlAlchemyEventRepository(EventRepository):
    def __init__(self, session: Session) -> None:
        self._session = session

    def add(self, event: Event) -> None:
        self._session.add(EventMapper.to_row(event))

    def get(self, event_id: str) -> Event | None:
        row = self._session.get(EventRow, event_id)
        return None if row is None else EventMapper.to_domain(row)

    def list_by_project(self, project_id: str) -> list[Event]:
        rows = self._session.scalars(
            select(EventRow)
            .where(EventRow.project_id == project_id)
            .order_by(EventRow.event_date, EventRow.event_id)
        )
        return [EventMapper.to_domain(r) for r in rows]


class SqlAlchemyIndicatorRepository(IndicatorRepository):
    def __init__(self, session: Session) -> None:
        self._session = session

    def add(self, indicator: Indicator) -> None:
        self._session.add(IndicatorMapper.to_row(indicator))

    def list_by_project(self, project_id: str) -> list[Indicator]:
        rows = self._session.scalars(
            select(IndicatorRow)
            .where(IndicatorRow.project_id == project_id)
            .order_by(IndicatorRow.created_at, IndicatorRow.indicator_id)
        )
        return [IndicatorMapper.to_domain(r) for r in rows]


class SqlAlchemyReferenceDataRepository(ReferenceDataRepository):
    def __init__(self, session: Session) -> None:
        self._session = session

    def participant_category_exists(self, name: str) -> bool:
        return self._session.get(ParticipantCategoryRow, name) is not None

    def material_type_exists(self, name: str) -> bool:
        return self._session.get(MaterialTypeRow, name) is not None
