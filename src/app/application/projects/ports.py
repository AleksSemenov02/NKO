from abc import ABC, abstractmethod

from app.domain.projects.models import Event, Indicator, Project, ProjectChange


class ProjectRepository(ABC):
    @abstractmethod
    def add(self, project: Project) -> None: ...

    @abstractmethod
    def get(self, project_id: str) -> Project | None: ...

    @abstractmethod
    def get_for_update(self, project_id: str) -> Project | None:
        """Читает проект с блокировкой строки до конца транзакции (для
        read-modify-write)."""

    @abstractmethod
    def update(self, project: Project) -> None: ...


class ProjectChangeRepository(ABC):
    """Журнал изменений проекта. Только добавление и чтение: записи не
    меняются и не удаляются."""

    @abstractmethod
    def add_many(self, changes: list[ProjectChange]) -> None: ...

    @abstractmethod
    def list_by_project(self, project_id: str) -> list[ProjectChange]: ...


class EventRepository(ABC):
    @abstractmethod
    def add(self, event: Event) -> None: ...

    @abstractmethod
    def get(self, event_id: str) -> Event | None: ...

    @abstractmethod
    def list_by_project(self, project_id: str) -> list[Event]: ...


class IndicatorRepository(ABC):
    @abstractmethod
    def add(self, indicator: Indicator) -> None: ...

    @abstractmethod
    def list_by_project(self, project_id: str) -> list[Indicator]: ...


class ReferenceDataRepository(ABC):
    """Справочники: категории участников и типы материалов."""

    @abstractmethod
    def participant_category_exists(self, name: str) -> bool: ...

    @abstractmethod
    def material_type_exists(self, name: str) -> bool: ...
