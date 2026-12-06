from dataclasses import asdict

from app.application.common.ports import Clock, IdGenerator, UseCase
from app.application.projects.dto import (
    CreateEventInput,
    CreateProjectInput,
    GetProjectHistoryQuery,
    IndicatorRegistered,
    RegisterIndicatorInput,
    UpdateProjectInput,
)
from app.application.unit_of_work import UnitOfWork
from app.domain.common.exceptions import (
    DomainValidationError,
    EntityNotFoundError
)
from app.domain.projects.interfaces import DeviationCalculator
from app.domain.projects.models import (
    Attachment,
    Event,
    Indicator,
    Participant,
    Project,
    ProjectCard,
    ProjectChange,
)


class CreateProjectUseCase(UseCase[CreateProjectInput, Project]):
    def __init__(self, uow: UnitOfWork, ids: IdGenerator, clock: Clock) -> None:
        self._uow = uow
        self._ids = ids
        self._clock = clock

    def execute(self, input_data: CreateProjectInput) -> Project:
        card = ProjectCard(**asdict(input_data.card))
        project = Project.create(
            project_id=self._ids.new_id("prj"), card=card, now=self._clock.now()
        )
        with self._uow as uow:
            uow.projects.add(project)
            uow.commit()
        return project


class UpdateProjectUseCase(UseCase[UpdateProjectInput, Project]):
    def __init__(self, uow: UnitOfWork, clock: Clock) -> None:
        self._uow = uow
        self._clock = clock

    def execute(self, input_data: UpdateProjectInput) -> Project:
        card = ProjectCard(**asdict(input_data.card))
        with self._uow as uow:
            project = uow.projects.get_for_update(input_data.project_id)
            if project is None:
                raise EntityNotFoundError(
                    f"Проект {input_data.project_id} не найден"
                )
            changes = project.apply_card(card, self._clock.now())
            if changes:
                uow.projects.update(project)
                uow.project_changes.add_many(changes)
            uow.commit()
        return project


class CreateEventUseCase(UseCase[CreateEventInput, Event]):
    def __init__(self, uow: UnitOfWork, ids: IdGenerator) -> None:
        self._uow = uow
        self._ids = ids

    def execute(self, input_data: CreateEventInput) -> Event:
        with self._uow as uow:
            if uow.projects.get(input_data.project_id) is None:
                raise EntityNotFoundError(
                    f"Проект {input_data.project_id} не найден"
                )

            participants = [
                Participant(p.pseudonym, p.category)
                for p in input_data.participants
            ]
            attachments = [
                Attachment(a.file_name, a.material_type, a.url)
                for a in input_data.attachments
            ]
            for category in {p.category for p in participants}:
                if not uow.reference_data.participant_category_exists(category):
                    raise DomainValidationError(
                        f"Неизвестная категория участника: {category}"
                    )
            for material_type in {a.material_type for a in attachments}:
                if not uow.reference_data.material_type_exists(material_type):
                    raise DomainValidationError(
                        f"Неизвестный тип материала: {material_type}"
                    )

            event = Event.create(
                event_id=self._ids.new_id("evt"),
                project_id=input_data.project_id,
                title=input_data.title,
                event_date=input_data.event_date,
                location=input_data.location,
                description=input_data.description,
                participants=participants,
                attachments=attachments,
            )
            uow.events.add(event)
            uow.commit()
        return event


class RegisterIndicatorUseCase(
    UseCase[RegisterIndicatorInput, IndicatorRegistered]
):
    def __init__(
        self,
        uow: UnitOfWork,
        ids: IdGenerator,
        clock: Clock,
        deviation_calculator: DeviationCalculator,
    ) -> None:
        self._uow = uow
        self._ids = ids
        self._clock = clock
        self._deviation = deviation_calculator

    def execute(
        self, input_data: RegisterIndicatorInput
    ) -> IndicatorRegistered:
        with self._uow as uow:
            if uow.projects.get(input_data.project_id) is None:
                raise EntityNotFoundError(
                    f"Проект {input_data.project_id} не найден"
                )
            event = uow.events.get(input_data.event_id)
            if event is None or event.project_id != input_data.project_id:
                raise EntityNotFoundError(
                    f"Мероприятие {input_data.event_id} не найдено "
                    f"в проекте {input_data.project_id}"
                )

            indicator = Indicator.create(
                indicator_id=self._ids.new_id("ind"),
                project_id=input_data.project_id,
                event_id=input_data.event_id,
                name=input_data.name,
                indicator_type=input_data.indicator_type,
                value=input_data.value,
                target_value=input_data.target_value,
                unit=input_data.unit,
                period=input_data.period,
                created_at=self._clock.now(),
            )
            deviation = self._deviation.calculate(
                indicator.value, indicator.target_value
            )
            uow.indicators.add(indicator)
            uow.commit()
        return IndicatorRegistered(indicator, deviation)


class GetProjectHistoryUseCase(
    UseCase[GetProjectHistoryQuery, list[ProjectChange]]
):
    def __init__(self, uow: UnitOfWork) -> None:
        self._uow = uow

    def execute(
        self, input_data: GetProjectHistoryQuery
    ) -> list[ProjectChange]:
        with self._uow as uow:
            if uow.projects.get(input_data.project_id) is None:
                raise EntityNotFoundError(
                    f"Проект {input_data.project_id} не найден"
                )
            return uow.project_changes.list_by_project(input_data.project_id)
