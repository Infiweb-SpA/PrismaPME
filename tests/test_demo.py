"""Pruebas de los datos de demostración (seed del contenedor)."""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

import pytest
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

from prismapme.infrastructure.db import models  # noqa: F401  (registra las tablas)
from prismapme.infrastructure.db.base import Base
from prismapme.infrastructure.db.demo import NOMBRE_ANIO, sembrar
from prismapme.infrastructure.db.engine import crear_fabrica_de_sesiones, crear_motor
from prismapme.infrastructure.db.models import AnioEscolar, Establecimiento, EstadoAnioEscolar
from prismapme.infrastructure.db.repository import RepositorioBase
from prismapme.infrastructure.db.unit_of_work import Alcance, UnitOfWork


@pytest.fixture
def fabrica(tmp_path: Path) -> Iterator[tuple[sessionmaker[Session], Engine]]:
    motor = crear_motor(f"sqlite:///{(tmp_path / 'demo.sqlite3').as_posix()}")
    Base.metadata.create_all(motor)
    yield crear_fabrica_de_sesiones(motor), motor
    motor.dispose()


def test_sembrar_crea_establecimiento_y_anio(
    fabrica: tuple[sessionmaker[Session], Engine],
) -> None:
    creadora, _ = fabrica

    resultado = sembrar(creadora)

    with UnitOfWork(creadora) as uow:
        repositorio = RepositorioBase(Establecimiento, uow.requiere_sesion())
        assert repositorio.contar() == 1
        anios = RepositorioBase(
            AnioEscolar, uow.requiere_sesion(), Alcance(resultado["establecimiento_id"])
        )
        lista = anios.listar()
        assert len(lista) == 1
        assert lista[0].nombre == NOMBRE_ANIO
        assert lista[0].estado is EstadoAnioEscolar.ACTIVO


def test_sembrar_es_idempotente(fabrica: tuple[sessionmaker[Session], Engine]) -> None:
    creadora, _ = fabrica

    primero = sembrar(creadora)
    segundo = sembrar(creadora)

    assert primero["establecimiento_id"] == segundo["establecimiento_id"]

    with UnitOfWork(creadora) as uow:
        assert RepositorioBase(Establecimiento, uow.requiere_sesion()).contar() == 1
        anios = RepositorioBase(
            AnioEscolar, uow.requiere_sesion(), Alcance(primero["establecimiento_id"])
        )
        assert anios.contar() == 1
