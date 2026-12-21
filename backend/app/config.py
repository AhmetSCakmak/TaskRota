from functools import lru_cache

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "sqlite:///./taskrota.db"
    jwt_secret: str = "dev-only-secret-change-me-0123456789abcdef"
    jwt_algorithm: str = "HS256"
    access_token_minutes: int = 60 * 24
    cors_origins: str = "http://localhost:5173"
    frontend_url: str = "http://localhost:5173"
    time_zone: str = "Europe/Istanbul"

    planning_horizon_weeks: int = 5
    reminder_window_hours: int = 24
    invitation_days: int = 7
    reminder_max_attempts: int = 3

    scheduler_enabled: bool = True
    scheduler_token: str = ""  # enables POST /api/internal/scheduler/run
    force_https: bool = False  # set true in production (NFR-02)

    email_backend: str = "console"
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_password: str = ""
    email_from: str = "TaskRota <no-reply@taskrota.local>"

    ai_provider: str = "none"
    ai_model: str = "gemini-3.5-flash-lite"
    # NFR-06: the hard cut-off, then the fallback. Drafts normally take 1-4 s (target: < 5 s).
    ai_timeout_seconds: float = 10.0
    ai_user_per_minute: int = 5
    ai_user_per_day: int = 50
    ai_daily_budget: int = 400  # all AI calls of the deployment per day (free-tier cap)
    gemini_api_key: str = ""
    anthropic_api_key: str = ""

    @field_validator("database_url")
    @classmethod
    def use_psycopg3(cls, v: str) -> str:
        """Hosting platforms give postgres:// or postgresql:// URLs; we use the psycopg 3 driver."""
        for prefix in ("postgres://", "postgresql://"):
            if v.startswith(prefix):
                return "postgresql+psycopg://" + v[len(prefix) :]
        return v

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
