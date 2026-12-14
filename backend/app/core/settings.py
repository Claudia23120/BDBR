from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

# The colla is in Barcelona: used for reminders and "current year" calculations.
APP_TIMEZONE = "Europe/Madrid"


class Settings(BaseSettings):
    """Application settings, read from environment variables (see .env.example)."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_env: str = "dev"
    frontend_url: str = "http://localhost:3000"
    cors_origins: str = "http://localhost:3000"

    # Shared with the frontend, hence the NUXT_PUBLIC_ name
    supabase_url: str = Field(default="", validation_alias="NUXT_PUBLIC_SUPABASE_URL")
    supabase_service_role_key: str = ""
    supabase_jwt_audience: str = "authenticated"
    database_url: str = ""

    upload_max_size_mb: int = Field(default=25, ge=1)
    upload_allowed_extensions: str = (
        "pdf,doc,docx,xls,xlsx,ppt,pptx,jpg,jpeg,png,webp,gif,heic"
    )

    @property
    def jwks_url(self) -> str:
        return f"{self.supabase_url.rstrip('/')}/auth/v1/.well-known/jwks.json"

    @property
    def jwt_issuer(self) -> str:
        return f"{self.supabase_url.rstrip('/')}/auth/v1"

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def is_prod(self) -> bool:
        return self.app_env == "prod"


@lru_cache
def get_settings() -> Settings:
    return Settings()
