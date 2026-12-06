from datetime import date, datetime
from decimal import Decimal
from typing import Self

from pydantic import BaseModel, Field, model_validator

from app.application.projects.dto import (
    AttachmentData, CreateEventInput, IndicatorRegistered, ParticipantData,
    ProjectCardData, RegisterIndicatorInput
)
from app.domain.projects.models import (
    ORG_SIZE_MAX, ORG_SIZE_MIN, Event, IndicatorType, Project, ProjectChange,
    ProjectStatus
)
from app.domain.projects.value_objects import (
    GRANT_ID_PATTERN, PSEUDONYM_PATTERN
)
from app.presentation.common.schemas import (
    FreeText, Ident, Optional64, Optional255, Str64, Str100, Str255,
    StrictRequest, Url
)


class ProjectRequest(StrictRequest):
    name: Str255
    fpg_grant_id: str = Field(
        pattern=f"^{GRANT_ID_PATTERN}$", max_length=64, examples=["ФПГ-2026-123456"]
    )
    start_date: date
    end_date: date
    org_size: int = Field(ge=ORG_SIZE_MIN, le=ORG_SIZE_MAX)
    description: FreeText | None = None

    @model_validator(mode="after")
    def _dates_in_order(self) -> Self:
        if self.end_date < self.start_date:
            raise ValueError("end_date не может быть раньше start_date")
        return self

    def to_card(self) -> ProjectCardData:
        return ProjectCardData(
            name=self.name,
            fpg_grant_id=self.fpg_grant_id,
            start_date=self.start_date,
            end_date=self.end_date,
            org_size=self.org_size,
            description=self.description,
        )


class ProjectCreatedResponse(BaseModel):
    project_id: str = Field(serialization_alias="id")
    status: ProjectStatus

    @classmethod
    def from_domain(cls, project: Project) -> Self:
        return cls(project_id=project.project_id, status=project.status)


class ProjectResponse(BaseModel):
    project_id: str = Field(serialization_alias="id")
    name: str
    fpg_grant_id: str
    start_date: date
    end_date: date
    org_size: int
    description: str | None
    status: ProjectStatus
    created_at: datetime
    updated_at: datetime

    @classmethod
    def from_domain(cls, project: Project) -> Self:
        return cls(**{name: getattr(project, name) for name in cls.model_fields})


class ProjectChangeResponse(BaseModel):
    field_name: str = Field(serialization_alias="field")
    old_value: str | None
    new_value: str | None
    changed_at: datetime

    @classmethod
    def from_domain(cls, change: ProjectChange) -> Self:
        return cls(
            field_name=change.field_name,
            old_value=change.old_value,
            new_value=change.new_value,
            changed_at=change.changed_at,
        )


class ParticipantRequest(StrictRequest):
    pseudonym: str = Field(pattern=f"^{PSEUDONYM_PATTERN}$", examples=["P-0a1b2c3d"])
    category: Str100


class AttachmentRequest(StrictRequest):
    file_name: Str255
    material_type: Str100
    url: Url


class EventRequest(StrictRequest):
    title: Str255
    event_date: date = Field(alias="date")
    location: Optional255 | None = None
    description: FreeText | None = None
    participants: list[ParticipantRequest] = Field(default_factory=list)
    attachments: list[AttachmentRequest] = Field(default_factory=list)

    def to_input(self, project_id: str) -> CreateEventInput:
        return CreateEventInput(
            project_id=project_id,
            title=self.title,
            event_date=self.event_date,
            location=self.location,
            description=self.description,
            participants=tuple(ParticipantData(p.pseudonym, p.category) for p in self.participants),
            attachments=tuple(
                AttachmentData(a.file_name, a.material_type, a.url) for a in self.attachments
            ),
        )


class EventCreatedResponse(BaseModel):
    event_id: str = Field(serialization_alias="id")
    participant_count: int

    @classmethod
    def from_domain(cls, event: Event) -> Self:
        return cls(event_id=event.event_id, participant_count=event.participant_count)


class IndicatorRequest(StrictRequest):
    name: Str255
    indicator_type: IndicatorType
    value: Decimal = Field(allow_inf_nan=False, max_digits=20, decimal_places=6)
    target_value: Decimal | None = Field(
        default=None, allow_inf_nan=False, max_digits=20, decimal_places=6
    )
    unit: Str64
    period: Optional64 | None = None
    event_id: Ident

    def to_input(self, project_id: str) -> RegisterIndicatorInput:
        return RegisterIndicatorInput(
            project_id=project_id,
            event_id=self.event_id,
            name=self.name,
            indicator_type=self.indicator_type,
            value=self.value,
            target_value=self.target_value,
            unit=self.unit,
            period=self.period,
        )


class IndicatorResponse(BaseModel):
    indicator_id: str = Field(serialization_alias="id")
    name: str
    indicator_type: IndicatorType
    value: float
    target_value: float | None
    unit: str
    period: str | None
    deviation_pct: float | None
    warning: str | None

    @classmethod
    def from_domain(cls, result: IndicatorRegistered) -> Self:
        i, d = result.indicator, result.deviation
        return cls(
            indicator_id=i.indicator_id,
            name=i.name,
            indicator_type=i.indicator_type,
            value=float(i.value),
            target_value=None if i.target_value is None else float(i.target_value),
            unit=i.unit,
            period=i.period,
            deviation_pct=None if d.deviation_pct is None else float(d.deviation_pct),
            warning=d.warning,
        )
