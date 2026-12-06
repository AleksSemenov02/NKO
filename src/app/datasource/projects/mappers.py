from decimal import Decimal

from app.datasource.entities import (
    AttachmentRow, EventRow, IndicatorRow, ParticipantRow, ProjectChangeRow,
    ProjectRow
)
from app.domain.projects.models import (
    Attachment, Event, Indicator, IndicatorType, Participant, Project,
    ProjectChange, ProjectStatus
)


class ProjectMapper:
    @staticmethod
    def to_domain(row: ProjectRow) -> Project:
        return Project(
            project_id=row.project_id,
            name=row.name,
            fpg_grant_id=row.fpg_grant_id,
            start_date=row.start_date,
            end_date=row.end_date,
            org_size=row.org_size,
            description=row.description,
            created_at=row.created_at,
            updated_at=row.updated_at,
            status=ProjectStatus(row.status),
        )

    @staticmethod
    def to_row(project: Project) -> ProjectRow:
        row = ProjectRow(
            project_id=project.project_id, created_at=project.created_at
        )
        ProjectMapper.copy_to_row(project, row)
        return row

    @staticmethod
    def copy_to_row(project: Project, row: ProjectRow) -> None:
        row.name = project.name
        row.fpg_grant_id = project.fpg_grant_id
        row.start_date = project.start_date
        row.end_date = project.end_date
        row.org_size = project.org_size
        row.description = project.description
        row.status = project.status.value
        row.updated_at = project.updated_at


class ProjectChangeMapper:
    @staticmethod
    def to_domain(row: ProjectChangeRow) -> ProjectChange:
        return ProjectChange(
            project_id=row.project_id,
            field_name=row.field_name,
            old_value=row.old_value,
            new_value=row.new_value,
            changed_at=row.changed_at,
        )

    @staticmethod
    def to_row(change: ProjectChange) -> ProjectChangeRow:
        return ProjectChangeRow(
            project_id=change.project_id,
            field_name=change.field_name,
            old_value=change.old_value,
            new_value=change.new_value,
            changed_at=change.changed_at,
        )


class EventMapper:
    @staticmethod
    def to_domain(row: EventRow) -> Event:
        return Event(
            event_id=row.event_id,
            project_id=row.project_id,
            title=row.title,
            event_date=row.event_date,
            location=row.location,
            description=row.description,
            participants=[
                Participant(p.pseudonym, p.category) for p in row.participants
            ],
            attachments=[
                Attachment(a.file_name, a.material_type, a.url)
                for a in row.attachments
            ],
        )

    @staticmethod
    def to_row(event: Event) -> EventRow:
        return EventRow(
            event_id=event.event_id,
            project_id=event.project_id,
            title=event.title,
            event_date=event.event_date,
            location=event.location,
            description=event.description,
            participants=[
                ParticipantRow(pseudonym=p.pseudonym, category=p.category)
                for p in event.participants
            ],
            attachments=[
                AttachmentRow(
                    file_name=a.file_name, material_type=a.material_type,
                    url=a.url
                ) for a in event.attachments
            ],
        )


class IndicatorMapper:
    @staticmethod
    def to_domain(row: IndicatorRow) -> Indicator:
        return Indicator(
            indicator_id=row.indicator_id,
            project_id=row.project_id,
            event_id=row.event_id,
            name=row.name,
            indicator_type=IndicatorType(row.indicator_type),
            value=Decimal(row.value),
            target_value=(
                None if row.target_value is None else Decimal(row.target_value)
            ),
            unit=row.unit,
            period=row.period,
            created_at=row.created_at,
        )

    @staticmethod
    def to_row(indicator: Indicator) -> IndicatorRow:
        return IndicatorRow(
            indicator_id=indicator.indicator_id,
            project_id=indicator.project_id,
            event_id=indicator.event_id,
            name=indicator.name,
            indicator_type=indicator.indicator_type.value,
            value=indicator.value,
            target_value=indicator.target_value,
            unit=indicator.unit,
            period=indicator.period,
            created_at=indicator.created_at,
        )
