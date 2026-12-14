"""Fixtures compartidas de las pruebas."""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session, sessionmaker

from prismapme.application import auth, rbac
from prismapme.config import Environment, LogFormat, Settings
from prismapme.domain.seguridad.catalogo import RolSistema
from prismapme.infrastructure.db import models  # noqa: F401  (registra las tablas)
from prismapme.infrastructure.db.base import Base
from prismapme.infrastructure.db.demo import CLAVE_ADMIN, CORREO_ADMIN
from prismapme.infrastructure.db.inmutabilidad import aplicar_disparadores_auditoria
from prismapme.infrastructure.db.models import Establecimiento
from prismapme.infrastructure.db.repository import RepositorioBase
from prismapme.infrastructure.db.unit_of_work import UnitOfWork
from prismapme.main import create_app, motor_de

NOMBRE_BASE = "Establecimiento Base"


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
def api_bd(tmp_path: Path) -> Iterator[TestClient]:
    """API con base temporal, catálogo RBAC y un Sostenedor con acceso base."""
    ajustes = Settings(
        environment=Environment.LOCAL,
        log_format=LogFormat.TEXT,
        log_level="WARNING",
        debug=True,
        database_url=f"sqlite:///{(tmp_path / 'api.sqlite3').as_posix()}",
    )
    app = create_app(ajustes)
    Base.metadata.create_all(motor_de(app))
    aplicar_disparadores_auditoria(motor_de(app))

    with UnitOfWork(app.state.fabrica_sesiones) as uow:
        usuario = auth.crear_usuario(
            uow,
            nombre="Director de Prueba",
            correo=CORREO_ADMIN,
            clave=CLAVE_ADMIN,
        )
        rbac.sembrar_catalogo(uow)
        establecimiento = RepositorioBase(
            Establecimiento, uow.requiere_sesion()
        ).agregar(Establecimiento(nombre=NOMBRE_BASE))
        rbac.asignar_rol(
            uow,
            usuario_id=usuario.id,
            rol_nombre=RolSistema.SOSTENEDOR.value,
            establecimiento_id=establecimiento.id,
        )

    with TestClient(app, raise_server_exceptions=False) as cliente:
        yield cliente


@pytest.fixture
def cliente_bd(api_bd: TestClient) -> TestClient:
    """Igual que `api_bd`, pero con la cabecera Authorization ya puesta."""
    respuesta = api_bd.post(
        "/api/auth/login", json={"correo": CORREO_ADMIN, "clave": CLAVE_ADMIN}
    )
    assert respuesta.status_code == 200, respuesta.text
    api_bd.headers["Authorization"] = f"Bearer {respuesta.json()['access_token']}"
    return api_bd


# --- utilidades para pruebas de RBAC --------------------------------------


def fabrica_de(cliente: TestClient) -> sessionmaker[Session]:
    return cliente.app.state.fabrica_sesiones  # type: ignore[no-any-return]


def crear_usuario_en_bd(
    cliente: TestClient, *, nombre: str, correo: str, clave: str
) -> str:
    """Crea un usuario directamente en la base y devuelve su id.

    No hay endpoint de alta de usuarios: eso llega en F1.5.
    """
    with UnitOfWork(fabrica_de(cliente)) as uow:
        usuario = auth.crear_usuario(uow, nombre=nombre, correo=correo, clave=clave)
        return usuario.id


def cabecera_de(cliente: TestClient, correo: str, clave: str) -> dict[str, str]:
    respuesta = cliente.post(
        "/api/auth/login", json={"correo": correo, "clave": clave}
    )
    assert respuesta.status_code == 200, respuesta.text
    return {"Authorization": f"Bearer {respuesta.json()['access_token']}"}
