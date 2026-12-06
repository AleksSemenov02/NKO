"""Фабрики тестовых данных (только для тестов)."""

from datetime import UTC, date, datetime
from decimal import Decimal

from app.domain.projects.models import (
    Attachment,
    Event,
    Indicator,
    IndicatorType,
    Participant,
    Project,
)
from app.domain.reports.models import Report, ReportStatus, ReportSummary

NOW = datetime(2026, 1, 1, tzinfo=UTC)


def make_project(**kw) -> Project:
    data = dict(
        project_id="prj_1",
        name="Проект",
        fpg_grant_id="ФПГ-2026-1",
        start_date=date(2026, 1, 1),
        end_date=date(2026, 12, 31),
        org_size=10,
        description="d",
        created_at=NOW,
        updated_at=NOW,
    )
    return Project(**{**data, **kw})


def make_event(**kw) -> Event:
    data = dict(
        event_id="evt_1",
        project_id="prj_1",
        title="Встреча",
        event_date=date(2026, 3, 10),
        location="Вена",
        description="Описание",
        participants=[Participant("P-0a1b2c3d", "волонтёр")],
        attachments=[Attachment("a.pdf", "фото", "https://x/a.pdf")],
    )
    return Event(**{**data, **kw})


def make_indicator(**kw) -> Indicator:
    data = dict(
        indicator_id="ind_1",
        project_id="prj_1",
        event_id="evt_1",
        name="Консультации",
        indicator_type=IndicatorType.QUANTITATIVE,
        value=Decimal("5"),
        target_value=Decimal("10"),
        unit="шт",
        period="месяц",
        created_at=NOW,
    )
    return Indicator(**{**data, **kw})


def make_report(pct: int = 100, status: ReportStatus = ReportStatus.DRAFT) -> Report:
    return Report(
        report_id="rpt_1",
        project_id="prj_1",
        period_start=date(2026, 1, 1),
        period_end=date(2026, 12, 31),
        status=status,
        summary=ReportSummary(0, 0, ()),
        completeness_pct=pct,
        created_at=NOW,
    )
