"""Settings loaded from the environment."""
from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Configuration for the service."""

    model_config = SettingsConfigDict(
        env_prefix="FOUNDATION_",
        env_file=".env",
        extra="ignore",
    )

    app_name: str = "Service Operating Foundation"
    environment: str = "local"
    host: str = "127.0.0.1"
    port: int = 8000
    database_url: str = "sqlite:///./data/foundation.db"
    log_level: str = "INFO"


@lru_cache
def get_settings() -> Settings:
    """Read settings once and cache them for this process."""
    return Settings()
