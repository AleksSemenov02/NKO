from typing import Annotated

from fastapi import Depends, Path, Request

from app.application.use_case_factory import UseCaseFactory


def get_use_cases(request: Request) -> UseCaseFactory:
    factory: UseCaseFactory = request.app.state.use_cases
    return factory


UseCases = Annotated[UseCaseFactory, Depends(get_use_cases)]

EntityId = Annotated[str, Path(pattern=r"^[^\x00]{1,200}$")]
