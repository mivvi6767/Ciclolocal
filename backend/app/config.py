from pathlib import Path
from typing import Literal
from urllib.parse import urlsplit

from pydantic import Field, SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy.engine import URL, make_url


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=(".env", "../.env"), extra="ignore", hide_input_in_errors=True)
    app_env: Literal["local", "test", "production"] = "local"
    demo_mode: bool = True
    database_url: SecretStr | None = None
    migration_database_url: SecretStr | None = None
    supabase_url: str = ""
    dataset_scope: Literal["demo", "live"] | None = None
    ingestion_enabled: bool = False
    ingestion_mode: Literal["prototype", "production"] = "prototype"
    prototype_catalogue_enabled: bool = False
    prototype_max_queries: int = Field(20, ge=1, le=20)
    prototype_max_pages: int = Field(30, ge=1, le=30)
    prototype_refresh_days: int = Field(7, ge=1, le=90)
    firecrawl_api_key: SecretStr = SecretStr("")
    ingestion_max_pages: int = Field(10, ge=1, le=100)
    ingestion_daily_credits: int = Field(30, ge=1, le=10000)
    ingestion_monthly_credits: int = Field(150, ge=1, le=100000)
    ingestion_credits_per_call: int = Field(2, ge=1, le=100)
    google_places_api_key: SecretStr = SecretStr("")
    google_places_enabled: bool = False
    osm_nominatim_url: str = ""
    osm_allow_public_nominatim: bool = False
    osm_user_agent: str = ""
    osm_overpass_url: str = "https://overpass-api.de/api/interpreter"
    catalogue_research_database_url: SecretStr | None = None
    allowed_origins: str = "http://localhost:3000,http://localhost:8081"
    geo_default_radius_km: int = Field(25, ge=1, le=500)
    geo_max_radius_km: int = Field(500, ge=1, le=500)
    stale_days: int = Field(30, ge=1, le=180)
    location_provider: Literal["local", "osm", "google"] = "osm"
    market_live_snapshot: Path | None = None
    market_noncommercial_research: bool = False
    market_regional_demo: bool = False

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

    @property
    def catalogue_scope(self) -> Literal["demo", "live"]:
        if self.dataset_scope:
            return self.dataset_scope
        return "demo" if self.demo_mode and self.app_env != "production" else "live"

    @property
    def consumer_catalogue_scope(self) -> Literal["demo", "live", "preview"]:
        if self.catalogue_scope == "live" and self.ingestion_mode == "prototype" and self.prototype_catalogue_enabled:
            return "preview"
        return self.catalogue_scope

    @property
    def migration_db_url(self) -> URL | None:
        runtime = self.db_url
        url = self.normalize_database_url(self.migration_database_url) if self.migration_database_url else runtime
        if url is None or url.get_backend_name() != "postgresql":
            if url is not None and self.app_env == "production":
                raise ValueError("Hosted migrations require PostgreSQL")
            if url is not None and runtime is not None and url != runtime:
                raise ValueError("Migration and runtime database targets differ")
            return url
        if url.port == 6543:
            raise ValueError("DDL requires a direct or session PostgreSQL connection")
        expected = urlsplit(self.supabase_url).hostname if self.supabase_url else None
        target = self.supabase_ref(url)
        if expected and expected.endswith(".supabase.co") and target != expected.split(".")[0]:
            raise ValueError("Migration connection does not match the configured Supabase project")
        if runtime is not None and (
            runtime.database != url.database or
            (self.supabase_ref(runtime) or runtime.host) != (target or url.host) or
            (not target and (runtime.port or 5432) != (url.port or 5432))
        ):
            raise ValueError("Migration and runtime database targets differ")
        return url

    @staticmethod
    def supabase_ref(url: URL) -> str | None:
        host = url.host or ""
        if host.startswith("db.") and host.endswith(".supabase.co"):
            return host.split(".")[1]
        if host.endswith(".pooler.supabase.com") and "." in (url.username or ""):
            return url.username.rsplit(".", 1)[-1]
        return None

    @staticmethod
    def normalize_database_url(value: SecretStr) -> URL:
        url = make_url(value.get_secret_value())
        if url.drivername in {"postgres", "postgresql"}:
            url = url.set(drivername="postgresql+psycopg")
        if Settings.supabase_ref(url) and url.query.get("sslmode") not in ("require", "verify-ca", "verify-full"):
            url = url.update_query_dict({"sslmode": "require"})
        return url

    def catalogue_import_url(self, scope: str) -> URL:
        if scope == "live" and self.catalogue_scope == "live" and self.db_url:
            return self.db_url
        if scope == "demo" and self.catalogue_scope == "demo" and self.db_url:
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
