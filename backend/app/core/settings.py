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

    r2_endpoint: str = ""
    r2_access_key_id: str = ""
    r2_secret_access_key: str = ""
    r2_bucket: str = ""
    # "auto" for Cloudflare R2; other S3-compatible services need their real region
    r2_region: str = "auto"
    r2_presign_expires_seconds: int = Field(default=300, ge=30, le=3600)

    # Runs the daily rehearsal reminders inside the backend process (not possible on Vercel,
    # where a Cron Job calls /internal/reminders instead)
    scheduler_enabled: bool = True
    # Set by Vercel itself at build and run time
    vercel: str = ""
    # Path the API is served under. Vercel hands the backend the full path ("/api/events"),
    # so there it defaults to "/api"; locally the API lives at the root.
    api_prefix: str = ""
    # Vercel Cron sends this as "Authorization: Bearer <secret>"
    cron_secret: str = ""

    # Web Push (VAPID). Generate once with `python -m app.scripts.generate_vapid_keys`
    vapid_public_key: str = ""
    vapid_private_key: str = ""
    vapid_subject: str = "mailto:admin@example.org"

    resend_api_key: str = ""
    email_from: str = ""

    # Route maps: OpenRouteService draws the walking route, Overpass (OpenStreetMap) finds
    # the street crossings. Only the ORS key is a secret; the URLs allow a self-hosted instance.
    ors_api_key: str = ""
    ors_base_url: str = "https://api.openrouteservice.org"
    overpass_url: str = "https://overpass-api.de/api/interpreter"
    route_default_city: str = "Barcelona"
    # How long street data and routes are kept before asking the services again
    geo_cache_days: int = Field(default=30, ge=1)

    upload_max_size_mb: int = Field(default=25, ge=1)
    upload_allowed_extensions: str = (
        "pdf,doc,docx,xls,xlsx,ppt,pptx,jpg,jpeg,png,webp,gif,heic"
    )

    @property
    def ors_configured(self) -> bool:
        return bool(self.ors_api_key)

    @property
    def on_vercel(self) -> bool:
        return bool(self.vercel)

    @property
    def push_configured(self) -> bool:
        return bool(self.vapid_public_key and self.vapid_private_key)

    @property
    def effective_api_prefix(self) -> str:
        prefix = self.api_prefix or ("/api" if self.on_vercel else "")
        return prefix.rstrip("/")

    @property
    def scheduler_active(self) -> bool:
        return self.scheduler_enabled and not self.on_vercel

    @property
    def upload_max_bytes(self) -> int:
        return self.upload_max_size_mb * 1024 * 1024

    @property
    def upload_extensions(self) -> list[str]:
        raw = self.upload_allowed_extensions.split(",")
        return [e.strip().lower().lstrip(".") for e in raw if e.strip()]

    @property
    def email_logo_url(self) -> str:
        """Logo for the emails: the PNG the frontend already serves (public once deployed)."""
        return f"{self.frontend_url.rstrip('/')}/img/logo-ocre.png"

    @property
    def email_configured(self) -> bool:
        return bool(self.resend_api_key and self.email_from)

    @property
    def storage_endpoint_url(self) -> str:
        """The endpoint with a scheme: providers like Backblaze show it without "https://"."""
        endpoint = self.r2_endpoint.strip().rstrip("/")
        return endpoint if "://" in endpoint or not endpoint else f"https://{endpoint}"

    @property
    def storage_configured(self) -> bool:
        return all(
            (self.r2_endpoint, self.r2_access_key_id, self.r2_secret_access_key, self.r2_bucket)
        ) and "<" not in self.r2_endpoint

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
