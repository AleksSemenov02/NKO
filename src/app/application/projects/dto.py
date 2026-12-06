from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from app.domain.projects.interfaces import DeviationResult
from app.domain.projects.models import Indicator, IndicatorType


@dataclass(frozen=True, slots=True)
class ProjectCardData:
    name: str
    fpg_grant_id: str
    start_date: date
    end_date: date
    org_size: int
    description: str | None


@dataclass(frozen=True, slots=True)
class CreateProjectInput:
    card: ProjectCardData


@dataclass(frozen=True, slots=True)
class UpdateProjectInput:
    project_id: str
    card: ProjectCardData


@dataclass(frozen=True, slots=True)
class ParticipantData:
    pseudonym: str
    category: str


@dataclass(frozen=True, slots=True)
class AttachmentData:
    file_name: str
    material_type: str
    url: str


@dataclass(frozen=True, slots=True)
class CreateEventInput:
    project_id: str
    title: str
    event_date: date | None
    location: str | None
    description: str | None
    participants: tuple[ParticipantData, ...]
    attachments: tuple[AttachmentData, ...]


@dataclass(frozen=True, slots=True)
class RegisterIndicatorInput:
    project_id: str
    event_id: str
    name: str
    indicator_type: IndicatorType
    value: Decimal
    target_value: Decimal | None
    unit: str
    period: str | None


@dataclass(frozen=True, slots=True)
class IndicatorRegistered:
    indicator: Indicator
    deviation: DeviationResult


@dataclass(frozen=True, slots=True)
class GetProjectHistoryQuery:
    project_id: str
