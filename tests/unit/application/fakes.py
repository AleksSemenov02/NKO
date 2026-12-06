"""In-memory реализации портов для тестов сценариев без БД."""

from datetime import UTC, datetime, timedelta

from app.application.common.ports import Clock, IdGenerator
from app.application.projects.ports import (
    EventRepository,
    IndicatorRepository,
    ProjectChangeRepository,
    ProjectRepository,
    ReferenceDataRepository,
)
from app.application.reports.ports import ReportRepository
from app.application.unit_of_work import UnitOfWork
from app.domain.projects.models import Event, Indicator, Project, ProjectChange
from app.domain.reports.models import Report


class FixedClock(Clock):
    def __init__(self, start: datetime | None = None) -> None:
        self._now = start or datetime(2026, 6, 1, 12, 0, tzinfo=UTC)

    def now(self) -> datetime:
        return self._now

    def advance(self, **kwargs: float) -> None:
        self._now += timedelta(**kwargs)


class SequentialIdGenerator(IdGenerator):
    def __init__(self) -> None:
        self._n = 0

    def new_id(self, prefix: str) -> str:
        self._n += 1
        return f"{prefix}_{self._n:04d}"


class InMemoryProjects(ProjectRepository):
    def __init__(self) -> None:
        self.items: dict[str, Project] = {}

    def add(self, project: Project) -> None:
        self.items[project.project_id] = project

    def get(self, project_id: str) -> Project | None:
        return self.items.get(project_id)

    def get_for_update(self, project_id: str) -> Project | None:
        return self.get(project_id)

    def update(self, project: Project) -> None:
        self.items[project.project_id] = project


class InMemoryChanges(ProjectChangeRepository):
    def __init__(self) -> None:
        self.items: list[ProjectChange] = []

    def add_many(self, changes: list[ProjectChange]) -> None:
        self.items.extend(changes)

    def list_by_project(self, project_id: str) -> list[ProjectChange]:
        return [c for c in self.items if c.project_id == project_id]


class InMemoryEvents(EventRepository):
    def __init__(self) -> None:
        self.items: dict[str, Event] = {}

    def add(self, event: Event) -> None:
        self.items[event.event_id] = event

    def get(self, event_id: str) -> Event | None:
        return self.items.get(event_id)

    def list_by_project(self, project_id: str) -> list[Event]:
        return [e for e in self.items.values() if e.project_id == project_id]


class InMemoryIndicators(IndicatorRepository):
    def __init__(self) -> None:
        self.items: dict[str, Indicator] = {}

    def add(self, indicator: Indicator) -> None:
        self.items[indicator.indicator_id] = indicator

    def list_by_project(self, project_id: str) -> list[Indicator]:
        return [i for i in self.items.values() if i.project_id == project_id]


class InMemoryReference(ReferenceDataRepository):
    def __init__(self) -> None:
        self.categories = {"волонтёр", "благополучатель", "сотрудник"}
        self.material_types = {"фото", "список участников", "акт"}

    def participant_category_exists(self, name: str) -> bool:
        return name in self.categories

    def material_type_exists(self, name: str) -> bool:
        return name in self.material_types


class InMemoryReports(ReportRepository):
    def __init__(self) -> None:
        self.items: dict[str, Report] = {}

    def add(self, report: Report) -> None:
        self.items[report.report_id] = report

    def get(self, report_id: str) -> Report | None:
        return self.items.get(report_id)

    def get_for_update(self, report_id: str) -> Report | None:
        return self.get(report_id)

    def update(self, report: Report) -> None:
        self.items[report.report_id] = report


class InMemoryUnitOfWork(UnitOfWork):
    def __init__(self) -> None:
        self._projects = InMemoryProjects()
        self._changes = InMemoryChanges()
        self._events = InMemoryEvents()
        self._indicators = InMemoryIndicators()
        self._reference = InMemoryReference()
        self._reports = InMemoryReports()
        self.commits = 0

    @property
    def projects(self) -> InMemoryProjects:
        return self._projects

    @property
    def project_changes(self) -> InMemoryChanges:
        return self._changes

    @property
    def events(self) -> InMemoryEvents:
        return self._events

    @property
    def indicators(self) -> InMemoryIndicators:
        return self._indicators

    @property
    def reference_data(self) -> InMemoryReference:
        return self._reference

    @property
    def reports(self) -> InMemoryReports:
        return self._reports

    def commit(self) -> None:
        self.commits += 1

    def rollback(self) -> None:  # изменения в памяти не откатываем — достаточно для тестов
        pass
