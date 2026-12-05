from fastapi import FastAPI


def create_app() -> FastAPI:
    _app = FastAPI(title="NKO Reporting API", version="0.1.0")

    @_app.get("/health", tags=["service"])
    def health() -> dict[str, str]:
        return {"status": "ok"}

    return _app


app = create_app()
