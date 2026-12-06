from app.application.common.ports import Clock, IdGenerator, UseCase
from app.application.reports.dto import BuildReportInput, SubmitReportInput
from app.application.unit_of_work import UnitOfWork
from app.domain.common.exceptions import EntityNotFoundError
from app.domain.common.value_objects import DateRange
from app.domain.reports.interfaces import (
    CompletenessCalculator,
    CompletenessContext,
    ReportAggregator,
    SubmitPolicy,
)
from app.domain.reports.models import Report, ReportStatus


class BuildReportUseCase(UseCase[BuildReportInput, Report]):
    def __init__(
        self,
        uow: UnitOfWork,
        ids: IdGenerator,
        clock: Clock,
        aggregator: ReportAggregator,
        completeness_calculator: CompletenessCalculator,
    ) -> None:
        self._uow = uow
        self._ids = ids
        self._clock = clock
        self._aggregator = aggregator
        self._completeness = completeness_calculator

    def execute(self, input_data: BuildReportInput) -> Report:
        period = DateRange(input_data.period_start, input_data.period_end)
        with self._uow as uow:
            project = uow.projects.get(input_data.project_id)
            if project is None:
                raise EntityNotFoundError(
                    f"Проект {input_data.project_id} не найден"
                )

            events = uow.events.list_by_project(project.project_id)
            indicators = uow.indicators.list_by_project(project.project_id)
            data = self._aggregator.select_period(
                period.start, period.end, events, indicators
            )
            summary = self._aggregator.summarize(data.indicators)
            completeness = self._completeness.calculate(
                CompletenessContext(
                    project=project,
                    events=data.events,
                    indicators=data.indicators,
                    project_event_ids=frozenset(e.event_id for e in events),
                )
            )

            report = Report(
                report_id=self._ids.new_id("rpt"),
                project_id=project.project_id,
                period_start=period.start,
                period_end=period.end,
                status=ReportStatus.DRAFT,
                summary=summary,
                completeness_pct=completeness.completeness_pct,
                created_at=self._clock.now(),
            )
            uow.reports.add(report)
            uow.commit()
        return report


class SubmitReportUseCase(UseCase[SubmitReportInput, Report]):
    def __init__(
        self, uow: UnitOfWork, clock: Clock, policy: SubmitPolicy
    ) -> None:
        self._uow = uow
        self._clock = clock
        self._policy = policy

    def execute(self, input_data: SubmitReportInput) -> Report:
        with self._uow as uow:
            report = uow.reports.get_for_update(input_data.report_id)
            if report is None:
                raise EntityNotFoundError(
                    f"Отчёт {input_data.report_id} не найден"
                )
            self._policy.ensure_can_submit(report)
            report.approve(self._clock.now())
            uow.reports.update(report)
            uow.commit()
        return report
