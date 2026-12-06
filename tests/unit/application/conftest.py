from datetime import date
from decimal import Decimal

import pytest

from app.application.projects.dto import (
    AttachmentData,
    CreateEventInput,
    CreateProjectInput,
    ParticipantData,
    ProjectCardData,
    RegisterIndicatorInput,
)
from app.application.projects.use_cases import (
    CreateEventUseCase,
    CreateProjectUseCase,
    RegisterIndicatorUseCase,
    UpdateProjectUseCase,
)
from app.application.reports.use_cases import BuildReportUseCase, SubmitReportUseCase
from app.application.unit_of_work import UnitOfWork
from app.domain.projects.deviation import PercentDeviationCalculator
from app.domain.projects.models import IndicatorType
from app.domain.reports.calculations import (
    EventCompletenessRule,
    IndicatorCompletenessRule,
    MinCompletenessSubmitPolicy,
    PeriodReportAggregator,
    ProjectCompletenessRule,
    RuleBasedCompletenessCalculator,
)
from tests.unit.application.fakes import FixedClock, InMemoryUnitOfWork, SequentialIdGenerator


class App:
    """Собранный набор сценариев поверх in-memory зависимостей."""

    def __init__(self, uow: UnitOfWork | None = None) -> None:
        self.uow = uow or InMemoryUnitOfWork()
        self.clock = FixedClock()
        ids = SequentialIdGenerator()
        deviation = PercentDeviationCalculator()
        self.create_project = CreateProjectUseCase(self.uow, ids, self.clock)
        self.update_project = UpdateProjectUseCase(self.uow, self.clock)
        self.create_event = CreateEventUseCase(self.uow, ids)
        self.register_indicator = RegisterIndicatorUseCase(self.uow, ids, self.clock, deviation)
        self.build_report = BuildReportUseCase(
            self.uow,
            ids,
            self.clock,
            PeriodReportAggregator(deviation),
            RuleBasedCompletenessCalculator(
                [ProjectCompletenessRule(), EventCompletenessRule(), IndicatorCompletenessRule()]
            ),
        )
        self.submit_report = SubmitReportUseCase(
            self.uow, self.clock, MinCompletenessSubmitPolicy(90)
        )

    # --- вспомогательные сценарии ---
    def card(self, **kw) -> ProjectCardData:
        data = dict(
            name="Помощь семьям",
            fpg_grant_id="ФПГ-2026-123",
            start_date=date(2026, 1, 1),
            end_date=date(2026, 12, 31),
            org_size=10,
            description="Описание",
        )
        return ProjectCardData(**{**data, **kw})

    def project(self, **kw):
        return self.create_project.execute(CreateProjectInput(self.card(**kw)))

    def event_input(self, project_id: str, **kw) -> CreateEventInput:
        data = dict(
            project_id=project_id,
            title="Консультация",
            event_date=date(2026, 3, 10),
            location="Москва",
            description="Описание",
            participants=(ParticipantData("P-0a1b2c3d", "волонтёр"),),
            attachments=(AttachmentData("list.pdf", "список участников", "https://x/list.pdf"),),
        )
        return CreateEventInput(**{**data, **kw})

    def event(self, project_id: str, **kw):
        return self.create_event.execute(self.event_input(project_id, **kw))

    def indicator_input(self, project_id: str, event_id: str, **kw) -> RegisterIndicatorInput:
        data = dict(
            project_id=project_id,
            event_id=event_id,
            name="Консультации",
            indicator_type=IndicatorType.QUANTITATIVE,
            value=Decimal("9"),
            target_value=Decimal("10"),
            unit="шт",
            period="месяц",
        )
        return RegisterIndicatorInput(**{**data, **kw})

    def indicator(self, project_id: str, event_id: str, **kw):
        return self.register_indicator.execute(self.indicator_input(project_id, event_id, **kw))


@pytest.fixture
def app() -> App:
    return App()
