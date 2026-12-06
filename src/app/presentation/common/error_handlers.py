from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.domain.common.exceptions import (
    DomainError,
    DomainValidationError,
    EntityNotFoundError,
    ReportAlreadyApprovedError,
    ReportIncompleteError,
)

_STATUS_BY_ERROR: dict[type[DomainError], int] = {
    EntityNotFoundError: 404,
    DomainValidationError: 422,
    ReportIncompleteError: 400,
    ReportAlreadyApprovedError: 409,
}


def status_for(error: DomainError) -> int:
    for error_type, code in _STATUS_BY_ERROR.items():
        if isinstance(error, error_type):
            return code
    return 400


def register_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(DomainError)
    async def handle_domain_error(_: Request, exc: DomainError) -> JSONResponse:
        return JSONResponse(
            status_code=status_for(exc), content={"detail": exc.message}
        )
