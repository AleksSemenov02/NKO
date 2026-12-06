from abc import ABC, abstractmethod

from app.application.common.ports import UseCase
from app.application.projects.dto import (
    CreateEventInput, CreateProjectInput, GetProjectHistoryQuery,
    IndicatorRegistered, RegisterIndicatorInput, UpdateProjectInput,
)
from app.application.reports.dto import BuildReportInput, SubmitReportInput
from app.domain.projects.models import Event, Project, ProjectChange
from app.domain.reports.models import Report


class UseCaseFactory(ABC):
    """Фабрика сценариев: на каждый запрос выдаёт сценарий со свежим
    UnitOfWork."""

    @abstractmethod
    def create_project(self) -> UseCase[CreateProjectInput, Project]: ...

    @abstractmethod
    def update_project(self) -> UseCase[UpdateProjectInput, Project]: ...

    @abstractmethod
    def get_project_history(self) -> UseCase[
        GetProjectHistoryQuery, list[ProjectChange]]: ...

    @abstractmethod
    def create_event(self) -> UseCase[CreateEventInput, Event]: ...

    @abstractmethod
    def register_indicator(self) -> UseCase[
        RegisterIndicatorInput, IndicatorRegistered]: ...

    @abstractmethod
    def build_report(self) -> UseCase[BuildReportInput, Report]: ...

    @abstractmethod
    def submit_report(self) -> UseCase[SubmitReportInput, Report]: ...
