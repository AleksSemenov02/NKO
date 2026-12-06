import datetime as dt
from collections.abc import Sequence
from dataclasses import dataclass, field, fields
from decimal import Decimal
from enum import StrEnum

from app.domain.common.exceptions import DomainValidationError
from app.domain.common.value_objects import DateRange
from app.domain.projects.value_objects import GrantId, Pseudonym

ORG_SIZE_MIN = 1
ORG_SIZE_MAX = 50
QUALITATIVE_MIN = Decimal(1)
QUALITATIVE_MAX = Decimal(5)


def _require_text(value: str | None, name: str) -> None:
    if value is None or not value.strip():
        raise DomainValidationError(f"{name} не может быть пустым")


def _as_text(value: object) -> str | None:
    return None if value is None else str(value)


class IndicatorType(StrEnum):
    QUANTITATIVE = "количественный"
    QUALITATIVE = "качественный"


class ProjectStatus(StrEnum):
    ACTIVE = "активный"


@dataclass(frozen=True, slots=True)
class ProjectCard:
    """Редактируемая карточка проекта. Инварианты проверяются при создании."""

    name: str
    fpg_grant_id: str
    start_date: dt.date
    end_date: dt.date
    org_size: int
    description: str | None

    def __post_init__(self) -> None:
        _require_text(self.name, "name")
        GrantId(self.fpg_grant_id)
        DateRange(self.start_date, self.end_date)
        if not ORG_SIZE_MIN <= self.org_size <= ORG_SIZE_MAX:
            raise DomainValidationError(
                f"org_size должен быть в диапазоне {ORG_SIZE_MIN}–"
                f"{ORG_SIZE_MAX}"
            )


@dataclass(frozen=True, slots=True)
class ProjectChange:
    """Запись журнала истории: одно изменение одного атрибута проекта."""

    project_id: str
    field_name: str
    old_value: str | None
    new_value: str | None
    changed_at: dt.datetime


@dataclass(slots=True)
class Project:
    project_id: str
    name: str
    fpg_grant_id: str
    start_date: dt.date
    end_date: dt.date
    org_size: int
    description: str | None
    created_at: dt.datetime
    updated_at: dt.datetime
    status: ProjectStatus = ProjectStatus.ACTIVE

    @classmethod
    def create(
        cls, *, project_id: str, card: ProjectCard, now: dt.datetime
    ) -> "Project":
        return cls(
            project_id=project_id,
            name=card.name,
            fpg_grant_id=card.fpg_grant_id,
            start_date=card.start_date,
            end_date=card.end_date,
            org_size=card.org_size,
            description=card.description,
            created_at=now,
            updated_at=now,
        )

    def apply_card(self, card: ProjectCard, changed_at: dt.datetime) -> list[
        ProjectChange]:
        """Применяет карточку и возвращает записи журнала только по реально
        изменённым полям."""
        changes: list[ProjectChange] = []
        for f in fields(card):
            old, new = getattr(self, f.name), getattr(card, f.name)
            if old != new:
                changes.append(ProjectChange(
                    self.project_id, f.name, _as_text(old), _as_text(new),
                    changed_at
                ))
                setattr(self, f.name, new)
        if changes:
            self.updated_at = changed_at
        return changes


@dataclass(frozen=True, slots=True)
class Participant:
    """Участник — только как pseudonym формата P-<8 hex-символов> и category."""

    pseudonym: str
    category: str

    def __post_init__(self) -> None:
        object.__setattr__(self, "pseudonym", Pseudonym(self.pseudonym).value)
        _require_text(self.category, "category")


@dataclass(frozen=True, slots=True)
class Attachment:
    file_name: str
    material_type: str
    url: str


@dataclass(slots=True)
class Event:
    event_id: str
    project_id: str
    title: str
    event_date: dt.date
    location: str | None
    description: str | None
    participants: list[Participant] = field(default_factory=list)
    attachments: list[Attachment] = field(default_factory=list)

    @classmethod
    def create(
        cls,
        *,
        event_id: str,
        project_id: str,
        title: str,
        event_date: dt.date | None,
        location: str | None,
        description: str | None,
        participants: Sequence[Participant],
        attachments: Sequence[Attachment],
    ) -> "Event":
        _require_text(title, "title")
        if event_date is None:
            raise DomainValidationError("date не может быть пустым")
        return cls(
            event_id=event_id,
            project_id=project_id,
            title=title,
            event_date=event_date,
            location=location,
            description=description,
            participants=list(participants),
            attachments=list(attachments),
        )

    @property
    def participant_count(self) -> int:
        return len(self.participants)


@dataclass(slots=True)
class Indicator:
    indicator_id: str
    project_id: str
    event_id: str
    name: str
    indicator_type: IndicatorType
    value: Decimal
    target_value: Decimal | None
    unit: str
    period: str | None
    created_at: dt.datetime

    @classmethod
    def create(
        cls,
        *,
        indicator_id: str,
        project_id: str,
        event_id: str,
        name: str,
        indicator_type: IndicatorType,
        value: Decimal,
        target_value: Decimal | None,
        unit: str,
        period: str | None,
        created_at: dt.datetime,
    ) -> "Indicator":
        _require_text(name, "name")
        _require_text(unit, "unit")
        if indicator_type is IndicatorType.QUALITATIVE:
            for label, number in (
                    ("value", value), ("target_value", target_value)
            ):
                if (
                    number is not None and
                    not QUALITATIVE_MIN <= number <= QUALITATIVE_MAX
                ):
                    raise DomainValidationError(
                        f"{label} качественного показателя должен быть в "
                        f"диапазоне 1–5"
                    )
        return cls(
            indicator_id=indicator_id,
            project_id=project_id,
            event_id=event_id,
            name=name,
            indicator_type=indicator_type,
            value=value,
            target_value=target_value,
            unit=unit,
            period=period,
            created_at=created_at,
        )
