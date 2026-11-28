from pathlib import Path
from typing import Literal
from urllib.parse import urlsplit

from pydantic import Field, SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy.engine import URL, make_url


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=(".env", "../.env"), extra="ignore")
    app_env: Literal["local", "test", "production"] = "local"
    demo_mode: bool = True
    database_url: SecretStr | None = None
    catalogue_research_database_url: SecretStr | None = None
    allowed_origins: str = "http://localhost:3000,http://localhost:8081"
    stale_days: int = Field(30, ge=1, le=180)
    location_provider: Literal["local"] = "local"
    market_live_snapshot: Path | None = None

    ai_enabled: bool = False
    ai_base_url: str = ""
    ai_api_key: SecretStr = SecretStr("")
    ai_model: str = ""
    ai_timeout_seconds: float = Field(20, gt=0, le=60)
    ai_max_retries: int = Field(1, ge=0, le=2)
    ai_max_output_tokens: int = Field(800, ge=100, le=2000)
    ai_structured_output: Literal["prompt_json", "json_object", "json_schema"] = "prompt_json"
    ai_enable_tool_calls: bool = False

    @field_validator("market_live_snapshot", mode="before")
    @classmethod
    def empty_market_snapshot(cls, value):
        return value or None

    @property
    def origins(self) -> list[str]:
        return [item.strip().rstrip("/") for item in self.allowed_origins.split(",") if item.strip()]

    @property
    def db_url(self) -> URL | None:
        if not self.database_url:
            return None
        return self.normalize_database_url(self.database_url)

    @staticmethod
    def normalize_database_url(value: SecretStr) -> URL:
        url = make_url(value.get_secret_value())
        if url.drivername in {"postgres", "postgresql"}:
            return url.set(drivername="postgresql+psycopg")
        return url

    def catalogue_import_url(self, scope: str) -> URL:
        if scope == "demo" and self.demo_mode and self.db_url:
            return self.db_url
        if (
            scope == "research"
            and not self.demo_mode
            and self.app_env != "production"
            and self.catalogue_research_database_url
        ):
            research = self.normalize_database_url(self.catalogue_research_database_url)
            demo = self.db_url
            if research.get_backend_name() != "postgresql" or (
                demo
                and demo.get_backend_name() == "postgresql"
                and (demo.host, demo.port or 5432, demo.database)
                == (research.host, research.port or 5432, research.database)
            ):
                raise ValueError("Use a distinct PostgreSQL database for research")
            return research
        raise ValueError("Import scope is not enabled in this environment or its database is unconfigured")

    @property
    def ai_configured(self) -> bool:
        if not (self.ai_enabled and self.ai_model and self.ai_api_key.get_secret_value()):
            return False
        try:
            url = urlsplit(self.ai_base_url)
            if not url.hostname or url.username or url.password or url.query or url.fragment:
                return False
            if url.path.rstrip("/").endswith("/chat/completions"):
                return False
            return url.scheme == "https" or (
                self.app_env != "production"
                and url.scheme == "http"
                and url.hostname in {"localhost", "127.0.0.1", "::1"}
            )
        except ValueError:
            return False

    @model_validator(mode="after")
    def validate_deployment(self):
        if "*" in self.origins or any(
            not origin.startswith(("http://", "https://")) or "/" in origin.split("://")[1]
            for origin in self.origins
        ):
            raise ValueError("ALLOWED_ORIGINS must contain exact HTTP(S) origins")
        if self.app_env == "production":
            if not self.db_url or self.db_url.get_backend_name() != "postgresql":
                raise ValueError("Production requires a PostgreSQL DATABASE_URL")
            if any(not origin.startswith("https://") for origin in self.origins):
                raise ValueError("Production origins must use HTTPS")
        return self
