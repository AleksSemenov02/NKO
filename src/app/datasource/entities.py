import datetime as dt
from decimal import Decimal
from typing import Any

from sqlalchemy import (
    BigInteger, CheckConstraint, Date, DateTime, ForeignKey,
    ForeignKeyConstraint, Identity, Index, Integer, MetaData, Numeric,
    String, Text, UniqueConstraint
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship

NAMING_CONVENTION = {
    "ix": "ix_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}

_TZ = DateTime(timezone=True)
_NUM = Numeric(20, 6)


class Base(DeclarativeBase):
    metadata = MetaData(naming_convention=NAMING_CONVENTION)


class ParticipantCategoryRow(Base):
    __tablename__ = "participant_categories"

    name: Mapped[str] = mapped_column(String(100), primary_key=True)


class MaterialTypeRow(Base):
    __tablename__ = "material_types"

    name: Mapped[str] = mapped_column(String(100), primary_key=True)


class ProjectRow(Base):
    __tablename__ = "projects"
    __table_args__ = (
        CheckConstraint("org_size BETWEEN 1 AND 50", name="org_size_range"),
        CheckConstraint("end_date >= start_date", name="dates_order"),
        CheckConstraint("fpg_grant_id ~ '^ФПГ-[0-9]{4}-[0-9]+$'",
                        name="fpg_grant_id_format"),
    )

    project_id: Mapped[str] = mapped_column("id", String(32), primary_key=True)
    name: Mapped[str] = mapped_column(String(255))
    fpg_grant_id: Mapped[str] = mapped_column(String(64))
    start_date: Mapped[dt.date] = mapped_column(Date)
    end_date: Mapped[dt.date] = mapped_column(Date)
    org_size: Mapped[int] = mapped_column(Integer)
    description: Mapped[str | None] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(32))
    created_at: Mapped[dt.datetime] = mapped_column(_TZ)
    updated_at: Mapped[dt.datetime] = mapped_column(_TZ)


class ProjectChangeRow(Base):
    """Журнал истории. Намеренно без ON DELETE CASCADE: записи не удаляются
    вместе с проектом."""

    __tablename__ = "project_change_log"
    __table_args__ = (
        Index("ix_project_change_log_project_id_id", "project_id", "id"),
    )

    change_id: Mapped[int] = mapped_column("id", BigInteger, Identity(),
                                           primary_key=True)
    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="RESTRICT"))
    field_name: Mapped[str] = mapped_column("field", String(64))
    old_value: Mapped[str | None] = mapped_column(Text)
    new_value: Mapped[str | None] = mapped_column(Text)
    changed_at: Mapped[dt.datetime] = mapped_column(_TZ)


class EventRow(Base):
    __tablename__ = "events"
    __table_args__ = (
        UniqueConstraint("id", "project_id", name="uq_events_id_project_id"),
        Index("ix_events_project_id_date", "project_id", "date"),
    )

    event_id: Mapped[str] = mapped_column("id", String(32), primary_key=True)
    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="RESTRICT"))
    title: Mapped[str] = mapped_column(String(255))
    event_date: Mapped[dt.date] = mapped_column("date", Date)
    location: Mapped[str | None] = mapped_column(String(255))
    description: Mapped[str | None] = mapped_column(Text)

    participants: Mapped[list["ParticipantRow"]] = relationship(
        cascade="all, delete-orphan", order_by="ParticipantRow.participant_id",
        lazy="selectin"
    )
    attachments: Mapped[list["AttachmentRow"]] = relationship(
        cascade="all, delete-orphan", order_by="AttachmentRow.attachment_id",
        lazy="selectin"
    )


class ParticipantRow(Base):
    __tablename__ = "participants"
    __table_args__ = (
        CheckConstraint("pseudonym ~ '^P-[0-9a-f]{8}$'",
                        name="pseudonym_format"),
    )

    participant_id: Mapped[int] = mapped_column("id", BigInteger, Identity(),
                                                primary_key=True)
    event_id: Mapped[str] = mapped_column(
        ForeignKey("events.id", ondelete="CASCADE"), index=True)
    pseudonym: Mapped[str] = mapped_column(String(10))
    category: Mapped[str] = mapped_column(
        ForeignKey("participant_categories.name", ondelete="RESTRICT")
    )


class AttachmentRow(Base):
    __tablename__ = "attachments"

    attachment_id: Mapped[int] = mapped_column("id", BigInteger, Identity(),
                                               primary_key=True)
    event_id: Mapped[str] = mapped_column(
        ForeignKey("events.id", ondelete="CASCADE"), index=True)
    file_name: Mapped[str] = mapped_column(String(255))
    material_type: Mapped[str] = mapped_column(
        ForeignKey("material_types.name", ondelete="RESTRICT")
    )
    url: Mapped[str] = mapped_column(Text)


class IndicatorRow(Base):
    __tablename__ = "indicators"
    __table_args__ = (
        ForeignKeyConstraint(
            ["event_id", "project_id"],
            ["events.id", "events.project_id"],
            name="fk_indicators_event_project",
            ondelete="RESTRICT",
        ),
        CheckConstraint(
            "indicator_type IN ('количественный', 'качественный')",
            name="indicator_type_valid"
        ),
        Index("ix_indicators_project_id_created_at", "project_id",
              "created_at"),
    )

    indicator_id: Mapped[str] = mapped_column("id", String(32),
                                              primary_key=True)
    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="RESTRICT"))
    event_id: Mapped[str] = mapped_column(String(32))
    name: Mapped[str] = mapped_column(String(255))
    indicator_type: Mapped[str] = mapped_column(String(32))
    value: Mapped[Decimal] = mapped_column(_NUM)
    target_value: Mapped[Decimal | None] = mapped_column(_NUM)
    unit: Mapped[str] = mapped_column(String(64))
    period: Mapped[str | None] = mapped_column(String(64))
    created_at: Mapped[dt.datetime] = mapped_column(_TZ)


class ReportRow(Base):
    __tablename__ = "reports"
    __table_args__ = (
        CheckConstraint("period_end >= period_start", name="period_order"),
        CheckConstraint("completeness_pct BETWEEN 0 AND 100",
                        name="completeness_range"),
        CheckConstraint("status IN ('черновик', 'утверждён')",
                        name="status_valid"),
    )

    report_id: Mapped[str] = mapped_column("id", String(32), primary_key=True)
    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="RESTRICT"), index=True
    )
    period_start: Mapped[dt.date] = mapped_column(Date)
    period_end: Mapped[dt.date] = mapped_column(Date)
    status: Mapped[str] = mapped_column(String(32))
    completeness_pct: Mapped[int] = mapped_column(Integer)
    summary: Mapped[dict[str, Any]] = mapped_column(JSONB)
    created_at: Mapped[dt.datetime] = mapped_column(_TZ)
    approved_at: Mapped[dt.datetime | None] = mapped_column(_TZ)
