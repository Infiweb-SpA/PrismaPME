"""Configuración de la aplicación, resuelta desde variables de entorno y ``.env``.

Cada variable usa el prefijo ``PRISMAPME_`` (ver ``.env.example``).
"""

from __future__ import annotations

from enum import StrEnum
from functools import lru_cache

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

SECRETO_DESARROLLO = "desarrollo-cambiar-antes-de-produccion"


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

    # Sesión (ADR-004). El secreto debe cambiar fuera del entorno local.
    jwt_secreto: str = SECRETO_DESARROLLO
    jwt_algoritmo: str = "HS256"
    # Cifrado en reposo de campos clínicos (ADR-008). Si está vacía se deriva
    # de jwt_secreto; en producción conviene fijar una clave propia.
    psicosocial_clave: str = ""
    minutos_access: int = 15
    dias_refresh: int = 7
    intentos_maximos: int = 5
    minutos_bloqueo: int = 15
    intentos_login_por_minuto: int = 20

    @model_validator(mode="after")
    def _exigir_secreto_cambiado(self) -> Settings:
        if self.environment is not Environment.LOCAL and self.jwt_secreto == SECRETO_DESARROLLO:
            raise ValueError(
                "PRISMAPME_JWT_SECRETO mantiene el valor de desarrollo. "
                "Cámbialo antes de usar onpremise o cloud."
            )
        return self


@lru_cache
def get_settings() -> Settings:
    """Devuelve la configuración, resolviéndola una sola vez por proceso."""
    return Settings()
