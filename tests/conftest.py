"""Fixtures compartidas de las pruebas."""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from prismapme.config import Environment, LogFormat, Settings
from prismapme.infrastructure.db import models  # noqa: F401  (registra las tablas)
from prismapme.infrastructure.db.base import Base
from prismapme.main import create_app, motor_de


@pytest.fixture
def settings() -> Settings:
    """Configuración aislada: no lee el .env del desarrollador."""
    return Settings(
        environment=Environment.LOCAL,
        log_format=LogFormat.TEXT,
        log_level="WARNING",
        debug=True,
    )


@pytest.fixture
def client(settings: Settings) -> Iterator[TestClient]:
    app = create_app(settings)
    # raise_server_exceptions=False para poder probar el handler de error 500.
    with TestClient(app, raise_server_exceptions=False) as cliente:
        yield cliente


@pytest.fixture
def cliente_bd(tmp_path: Path) -> Iterator[TestClient]:
    """Cliente con una base SQLite temporal y el esquema ya creado."""
    ajustes = Settings(
        environment=Environment.LOCAL,
        log_format=LogFormat.TEXT,
        log_level="WARNING",
        debug=True,
        database_url=f"sqlite:///{(tmp_path / 'api.sqlite3').as_posix()}",
    )
    app = create_app(ajustes)
    Base.metadata.create_all(motor_de(app))
    with TestClient(app, raise_server_exceptions=False) as cliente:
        yield cliente
