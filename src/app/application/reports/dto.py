from dataclasses import dataclass
from datetime import date


@dataclass(frozen=True, slots=True)
class BuildReportInput:
    project_id: str
    period_start: date
    period_end: date


@dataclass(frozen=True, slots=True)
class SubmitReportInput:
    report_id: str
