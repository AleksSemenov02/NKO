from fastapi import APIRouter, status

from app.application.reports.dto import SubmitReportInput
from app.presentation.common.dependencies import EntityId, UseCases
from app.presentation.reports.schemas import ReportRequest, ReportResponse

router = APIRouter(prefix="/api/v1/reports", tags=["reports"])


@router.post(
    "",
    response_model=ReportResponse,
    status_code=status.HTTP_201_CREATED
)
def build_report(body: ReportRequest, use_cases: UseCases) -> ReportResponse:
    report = use_cases.build_report().execute(body.to_input())
    return ReportResponse.from_domain(report)


@router.post(
    "/{report_id}/submit",
    response_model=ReportResponse
)
def submit_report(report_id: EntityId, use_cases: UseCases) -> ReportResponse:
    report = use_cases.submit_report().execute(SubmitReportInput(report_id))
    return ReportResponse.from_domain(report)
