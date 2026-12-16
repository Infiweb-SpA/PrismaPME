from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Prisma PME"
    debug: bool = False
    secret_key: str = "change-me-in-production-please-use-a-long-random-string"
    database_url: str = "sqlite:///./prismapme.db"
    session_cookie_name: str = "prismapme_session"
    session_max_age: int = 86400
    session_idle_timeout_minutes: int = 30
    reuniones_solo_miercoles: bool = True

    model_config = SettingsConfigDict(
        env_prefix="PRISMAPME_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    return Settings()
