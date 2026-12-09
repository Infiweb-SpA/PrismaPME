"""Fixtures compartidas de las pruebas."""

from __future__ import annotations

from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient

from prismapme.config import Environment, LogFormat, Settings
from prismapme.main import create_app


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
