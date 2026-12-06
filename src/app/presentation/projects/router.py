from fastapi import APIRouter, status

from app.application.projects.dto import (
    CreateProjectInput, GetProjectHistoryQuery, UpdateProjectInput
)
from app.presentation.common.dependencies import EntityId, UseCases
from app.presentation.projects.schemas import (
    EventCreatedResponse, EventRequest, IndicatorRequest, IndicatorResponse,
    ProjectChangeResponse, ProjectCreatedResponse, ProjectRequest,
    ProjectResponse
)

router = APIRouter(prefix="/api/v1/projects", tags=["projects"])


@router.post(
    "",
    response_model=ProjectCreatedResponse,
    status_code=status.HTTP_201_CREATED
)
def create_project(
    body: ProjectRequest, use_cases: UseCases
) -> ProjectCreatedResponse:
    project = use_cases.create_project().execute(
        CreateProjectInput(card=body.to_card())
    )
    return ProjectCreatedResponse.from_domain(project)


@router.put(
    "/{project_id}",
    response_model=ProjectResponse
)
def update_project(
    project_id: EntityId, body: ProjectRequest, use_cases: UseCases
) -> ProjectResponse:
    project = use_cases.update_project().execute(
        UpdateProjectInput(project_id=project_id, card=body.to_card())
    )
    return ProjectResponse.from_domain(project)


@router.get(
    "/{project_id}/history",
    response_model=list[ProjectChangeResponse]
)
def get_project_history(
    project_id: EntityId, use_cases: UseCases
) -> list[ProjectChangeResponse]:
    changes = use_cases.get_project_history().execute(
        GetProjectHistoryQuery(project_id)
    )
    return [ProjectChangeResponse.from_domain(c) for c in changes]


@router.post(
    "/{project_id}/events",
    response_model=EventCreatedResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_event(
    project_id: EntityId, body: EventRequest, use_cases: UseCases
) -> EventCreatedResponse:
    event = use_cases.create_event().execute(body.to_input(project_id))
    return EventCreatedResponse.from_domain(event)


@router.post(
    "/{project_id}/indicators",
    response_model=IndicatorResponse,
    status_code=status.HTTP_201_CREATED,
)
def register_indicator(
    project_id: EntityId, body: IndicatorRequest, use_cases: UseCases
) -> IndicatorResponse:
    result = use_cases.register_indicator().execute(body.to_input(project_id))
    return IndicatorResponse.from_domain(result)
