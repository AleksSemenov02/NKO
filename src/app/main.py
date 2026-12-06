from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.application.use_case_factory import UseCaseFactory
from app.infrastructure.config import get_settings
from app.infrastructure.container import Container
from app.presentation.common.error_handlers import register_error_handlers
from app.presentation.projects.router import router as projects_router
from app.presentation.reports.router import router as reports_router


def create_app(use_cases: UseCaseFactory | None = None) -> FastAPI:
    @asynccontextmanager
    async def lifespan(app_api: FastAPI) -> AsyncIterator[None]:
        owned: Container | None = None
        if use_cases is None:
            owned = Container.from_settings(get_settings())
            app_api.state.use_cases = owned
        else:
            app_api.state.use_cases = use_cases
        try:
            yield
        finally:
            if owned is not None:
                owned.close()

    _app = FastAPI(
        title="NKO Reporting API",
        version="1.0.0",
        description="Учёт проектов НКО и подготовка отчётных сводок (ФПГ).",
        lifespan=lifespan,
    )
    register_error_handlers(_app)
    _app.include_router(projects_router)
    _app.include_router(reports_router)

    @_app.get("/health", tags=["service"])
    def health() -> dict[str, str]:
        return {"status": "ok"}

    return _app


app = create_app()
