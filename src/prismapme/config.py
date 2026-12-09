"""Configuración de la aplicación, resuelta desde variables de entorno y ``.env``.

Cada variable usa el prefijo ``PRISMAPME_`` (ver ``.env.example``).
"""

from __future__ import annotations

from enum import StrEnum
from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Environment(StrEnum):
    """Modo de despliegue (ADR de despliegue dual)."""

    LOCAL = "local"
    ONPREMISE = "onpremise"
    CLOUD = "cloud"


class LogFormat(StrEnum):
    TEXT = "text"
    JSON = "json"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="PRISMAPME_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "PrismaPME"
    app_version: str = "0.1.0"
    environment: Environment = Environment.LOCAL
    api_prefix: str = "/api"
    database_url: str = "sqlite:///./prismapme.sqlite3"
    log_level: str = "INFO"
    log_format: LogFormat = LogFormat.TEXT
    debug: bool = False


@lru_cache
def get_settings() -> Settings:
    """Devuelve la configuración, resolviéndola una sola vez por proceso."""
    return Settings()
