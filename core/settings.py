from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

from core.paths import PROJECT_ROOT


class Settings(BaseSettings):
    database_url: str = Field(..., alias="DATABASE_URL")
    tmdb_access_token: str | None = Field(default=None, alias="TMDB_ACCESS_TOKEN")

    model_config = SettingsConfigDict(
        env_file=PROJECT_ROOT / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
