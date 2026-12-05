from decimal import Decimal
from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Конфигурация приложения; значения читаются из окружения или .env."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    postgres_user: str = "nko"
    postgres_password: str = "nko_password"
    postgres_db: str = "nko_reports"
    postgres_host: str = "localhost"
    postgres_port: int = 5432

    app_host: str = "0.0.0.0"
    app_port: int = 8000
    log_level: str = "info"
    seed_demo_data: bool = True

    deviation_warning_threshold_pct: Decimal = Field(default=Decimal("30"), gt=0)
    submit_min_completeness_pct: int = Field(default=90, ge=0, le=100)

    @property
    def database_url(self) -> str:
        return (
            f"postgresql+psycopg://{self.postgres_user}:{self.postgres_password}"
            f"@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"
        )


@lru_cache
def get_settings() -> Settings:
    return Settings()
