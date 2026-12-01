from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime configuration, loaded from environment variables and .env."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    mqtt_host: str = "localhost"
    mqtt_port: int = 1883
    mqtt_username: str | None = None
    mqtt_password: str | None = None
    mqtt_base_topic: str = "esp-home"
    mqtt_enabled: bool = True

    config_dir: Path = Path("config")
    database_url: str = "sqlite+aiosqlite:///./data/hub.db"
    history_retention_days: int = 30
    log_level: str = "INFO"

    @property
    def mqtt_user(self) -> str | None:
        return self.mqtt_username or None

    @property
    def mqtt_pass(self) -> str | None:
        return self.mqtt_password or None


@lru_cache
def get_settings() -> Settings:
    return Settings()
