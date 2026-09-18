"""Environment-backed runtime configuration."""
from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Service settings with a self-contained local default."""

    model_config = SettingsConfigDict(
        env_prefix="FOUNDATION_",
        env_file=".env",
        extra="ignore",
    )

    app_name: str = "service-operating-foundation"
    environment: str = "local"
    host: str = "127.0.0.1"
    port: int = 8000
    database_url: str = "sqlite:///./data/foundation.db"
    log_level: str = "INFO"


@lru_cache
def get_settings() -> Settings:
    """Parse configuration once per process."""
    return Settings()
