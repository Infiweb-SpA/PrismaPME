"""Prueba que las migraciones se apliquen, reviertan y vuelvan a aplicar.

Es el DoD de F0.3: una migración que no se puede revertir bloquea cualquier
corrección en producción.
"""

from __future__ import annotations

from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import Engine, create_engine, inspect

RAIZ = Path(__file__).resolve().parent.parent


def _configuracion(url: str) -> Config:
    configuracion = Config(str(RAIZ / "alembic.ini"))
    configuracion.set_main_option("script_location", str(RAIZ / "migrations"))
    configuracion.set_main_option("prepend_sys_path", str(RAIZ / "src"))
    configuracion.set_main_option("sqlalchemy.url", url)
    return configuracion


@pytest.fixture
def url(tmp_path: Path) -> str:
    return f"sqlite:///{(tmp_path / 'migracion.sqlite3').as_posix()}"


@pytest.fixture
def motor(url: str) -> Engine:
    motor = create_engine(url)
    yield motor
    motor.dispose()


def test_la_migracion_es_reversible(url: str, motor: Engine) -> None:
    configuracion = _configuracion(url)

    command.upgrade(configuracion, "head")
    tablas = set(inspect(motor).get_table_names())
    assert {"establecimiento", "anio_escolar", "alembic_version"} <= tablas

    command.downgrade(configuracion, "base")
    tablas = set(inspect(motor).get_table_names())
    assert "establecimiento" not in tablas
    assert "anio_escolar" not in tablas

    command.upgrade(configuracion, "head")
    assert "anio_escolar" in set(inspect(motor).get_table_names())


def test_la_migracion_crea_la_clave_foranea(url: str, motor: Engine) -> None:
    command.upgrade(_configuracion(url), "head")

    claves = inspect(motor).get_foreign_keys("anio_escolar")
    assert any(clave["referred_table"] == "establecimiento" for clave in claves)


def test_la_migracion_crea_la_restriccion_del_estado(url: str, motor: Engine) -> None:
    command.upgrade(_configuracion(url), "head")

    restricciones = inspect(motor).get_check_constraints("anio_escolar")
    assert any(
        "ACTIVO" in (restriccion.get("sqltext") or "") for restriccion in restricciones
    ), restricciones
