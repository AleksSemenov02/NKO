from sqlalchemy.orm import Session, sessionmaker

from app.application.common.ports import Clock, IdGenerator, UseCase
from app.application.projects.dto import (
    CreateEventInput, CreateProjectInput, GetProjectHistoryQuery,
    IndicatorRegistered, RegisterIndicatorInput, UpdateProjectInput,
)
from app.application.projects.use_cases import (
    CreateEventUseCase, CreateProjectUseCase, GetProjectHistoryUseCase,
    RegisterIndicatorUseCase, UpdateProjectUseCase,
)
from app.application.reports.dto import BuildReportInput, SubmitReportInput
from app.application.reports.use_cases import (
    BuildReportUseCase, SubmitReportUseCase
)
from app.application.unit_of_work import UnitOfWork
from app.application.use_case_factory import UseCaseFactory
from app.datasource.session import create_db_engine, create_session_factory
from app.datasource.unit_of_work import SqlAlchemyUnitOfWork
from app.domain.projects.deviation import PercentDeviationCalculator
from app.domain.projects.interfaces import DeviationCalculator
from app.domain.projects.models import Event, Project, ProjectChange
from app.domain.reports.calculations import (
    EventCompletenessRule, IndicatorCompletenessRule,
    MinCompletenessSubmitPolicy, PeriodReportAggregator,
    ProjectCompletenessRule, RuleBasedCompletenessCalculator
)
from app.domain.reports.interfaces import (
    CompletenessCalculator, ReportAggregator, SubmitPolicy,
)
from app.domain.reports.models import Report
from app.infrastructure.adapters import PrefixedIdGenerator, SystemClock
from app.infrastructure.config import Settings


class Container(UseCaseFactory):
    """Composition root: единственное место, где абстракции связываются с
    реализациями."""

    def __init__(
        self,
        settings: Settings,
        session_factory: sessionmaker[Session],
        clock: Clock | None = None,
        ids: IdGenerator | None = None,
    ) -> None:
        self._session_factory = session_factory
        self._clock: Clock = clock or SystemClock()
        self._ids: IdGenerator = ids or PrefixedIdGenerator()

        # stateless-расчётчики создаются один раз
        self._deviation: DeviationCalculator = PercentDeviationCalculator(
            settings.deviation_warning_threshold_pct
        )
        self._aggregator: ReportAggregator = PeriodReportAggregator(
            self._deviation
        )
        self._completeness: CompletenessCalculator = (
            RuleBasedCompletenessCalculator([
                ProjectCompletenessRule(), EventCompletenessRule(),
                IndicatorCompletenessRule()
            ])
        )
        self._submit_policy: SubmitPolicy = MinCompletenessSubmitPolicy(
            settings.submit_min_completeness_pct
        )

    @classmethod
    def from_settings(cls, settings: Settings) -> "Container":
        engine = create_db_engine(settings.database_url)
        container = cls(settings, create_session_factory(engine))
        container._engine = engine  # type: ignore[attr-defined]
        return container

    def close(self) -> None:
        engine = getattr(self, "_engine", None)
        if engine is not None:
            engine.dispose()

    def _uow(self) -> UnitOfWork:
        return SqlAlchemyUnitOfWork(self._session_factory)

    def create_project(self) -> UseCase[CreateProjectInput, Project]:
        return CreateProjectUseCase(self._uow(), self._ids, self._clock)

    def update_project(self) -> UseCase[UpdateProjectInput, Project]:
        return UpdateProjectUseCase(self._uow(), self._clock)

    def get_project_history(self) -> UseCase[
        GetProjectHistoryQuery, list[ProjectChange]
    ]:
        return GetProjectHistoryUseCase(self._uow())

    def create_event(self) -> UseCase[CreateEventInput, Event]:
        return CreateEventUseCase(self._uow(), self._ids)

    def register_indicator(self) -> UseCase[
        RegisterIndicatorInput, IndicatorRegistered
    ]:
        return RegisterIndicatorUseCase(
            self._uow(), self._ids, self._clock, self._deviation
        )

    def build_report(self) -> UseCase[BuildReportInput, Report]:
        return BuildReportUseCase(
            self._uow(), self._ids, self._clock, self._aggregator,
            self._completeness
        )

    def submit_report(self) -> UseCase[SubmitReportInput, Report]:
        return SubmitReportUseCase(
            self._uow(), self._clock, self._submit_policy
        )
