"""Centralized backend settings and CAREMESH AI brand metadata."""

from functools import lru_cache
from typing import List

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


BRAND_CONFIG = {
    "app_name": "CAREMESH AI",
    "tagline": "CONNECT \u2022 COORDINATE \u2022 CARE",
    "engine_name": "MediGrid Intelligence",
    "event_name": "Health Hackathon 3.0",
    "caremesh_id_prefix": "CM",
    "prototype_disclaimer": (
        "Health Hackathon 3.0 Prototype: Uses synthetic facility, inventory, and "
        "patient data. Does not provide medical diagnosis, automated prescribing, "
        "automatic medicine transfers, or live ambulance dispatch."
    ),
    "colors": {
        "deep_teal": "#075E63",
        "primary_teal": "#0D9488",
        "navy": "#12344A",
        "background": "#F4F8FA",
        "white": "#FFFFFF",
        "light_blue": "#E8F2F8",
        "light_green": "#E7F5EE",
        "main_text": "#203342",
    },
}


class Settings(BaseSettings):
    """Runtime application settings loaded from environment variables or .env."""

    model_config = SettingsConfigDict(
        env_file=(".env", "../.env"),
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    APP_NAME: str = BRAND_CONFIG["app_name"]
    ENVIRONMENT: str = "development"

    # Database
    DATABASE_URL: str = ""
    DIRECT_DATABASE_URL: str = ""
    DB_USE_SESSION_POOLER: bool = True
    DB_SSL_MODE: str = "require"
    DB_POOL_SIZE: int = 5
    DB_MAX_OVERFLOW: int = 5
    DB_ECHO_SQL: bool = False

    # Security / Auth
    SECRET_KEY: str = Field(
        default="dev-only-insecure-change-me-in-env-at-least-32-bytes",
        min_length=16,
    )
    COOKIE_NAME: str = "caremesh_session"
    COOKIE_SECURE: bool = False
    COOKIE_SAMESITE: str = "lax"
    SESSION_EXPIRE_HOURS: int = 24

    # CORS
    CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173"

    @property
    def cors_origins_list(self) -> List[str]:
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]

    @property
    def is_database_configured(self) -> bool:
        if not self.DATABASE_URL:
            return False
        lowered = self.DATABASE_URL.lower()
        if "[your-database-password]" in lowered or "your-database-password" in lowered:
            return False
        return lowered.startswith("postgres://") or lowered.startswith("postgresql")


@lru_cache
def get_settings() -> Settings:
    return Settings()
