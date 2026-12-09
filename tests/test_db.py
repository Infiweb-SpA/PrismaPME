"""Pruebas de la capa de datos: pragmas, integridad, alcance y transacción."""

from __future__ import annotations

import uuid
from collections.abc import Iterator
from pathlib import Path

import pytest
from sqlalchemy import Engine, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, sessionmaker

from prismapme.infrastructure.db import models  # noqa: F401  (registra las tablas)
from prismapme.infrastructure.db.base import Base
from prismapme.infrastructure.db.engine import crear_fabrica_de_sesiones, crear_motor
from prismapme.infrastructure.db.models import AnioEscolar, Establecimiento
from prismapme.infrastructure.db.repository import AlcanceRequeridoError, RepositorioBase
from prismapme.infrastructure.db.types import nuevo_id
from prismapme.infrastructure.db.unit_of_work import Alcance, UnitOfWork


@pytest.fixture
def motor(tmp_path: Path) -> Iterator[Engine]:
    url = f"sqlite:///{(tmp_path / 'prueba.sqlite3').as_posix()}"
    motor = crear_motor(url)
    Base.metadata.create_all(motor)
    yield motor
    motor.dispose()


@pytest.fixture
def fabrica(motor: Engine) -> sessionmaker[Session]:
    return crear_fabrica_de_sesiones(motor)


def _crear_establecimiento(fabrica: sessionmaker[Session], nombre: str) -> str:
    with UnitOfWork(fabrica) as uow:
        entidad = RepositorioBase(Establecimiento, uow.requiere_sesion()).agregar(
            Establecimiento(nombre=nombre)
        )
        return entidad.id


# --- pragmas ---------------------------------------------------------------


def test_pragmas_de_sqlite_se_aplican(motor: Engine) -> None:
    with motor.connect() as conexion:
        assert conexion.exec_driver_sql("PRAGMA journal_mode").scalar() == "wal"
        assert conexion.exec_driver_sql("PRAGMA foreign_keys").scalar() == 1
        assert conexion.exec_driver_sql("PRAGMA busy_timeout").scalar() == 5000


def test_las_claves_foraneas_se_hacen_cumplir(fabrica: sessionmaker[Session]) -> None:
    with pytest.raises(IntegrityError), UnitOfWork(fabrica) as uow:
        RepositorioBase(
            AnioEscolar, uow.requiere_sesion(), Alcance("establecimiento-inexistente")
        ).agregar(AnioEscolar(nombre="2026"))


def test_el_estado_solo_admite_valores_del_catalogo(
    fabrica: sessionmaker[Session], motor: Engine
) -> None:
    """La restricción se prueba con SQL directo: la validación de Python la taparía."""
    identificador = _crear_establecimiento(fabrica, "Liceo")

    with pytest.raises(IntegrityError), motor.begin() as conexion:
        conexion.execute(
            text(
                "INSERT INTO anio_escolar "
                "(id, establecimiento_id, nombre, estado, creado_en, actualizado_en) "
                "VALUES (:id, :establecimiento_id, :nombre, :estado, :creado, :creado)"
            ),
            {
                "id": "prueba-estado-invalido",
                "establecimiento_id": identificador,
                "nombre": "2027",
                "estado": "BORRACHO",
                "creado": "2026-01-01 00:00:00",
            },
        )


# --- alcance ---------------------------------------------------------------


def test_el_repositorio_exige_alcance_en_entidades_con_establecimiento(
    fabrica: sessionmaker[Session],
) -> None:
    with UnitOfWork(fabrica) as uow, pytest.raises(AlcanceRequeridoError):
        RepositorioBase(AnioEscolar, uow.requiere_sesion())


def test_el_repositorio_no_exige_alcance_para_entidades_globales(
    fabrica: sessionmaker[Session],
) -> None:
    with UnitOfWork(fabrica) as uow:
        repositorio = RepositorioBase(Establecimiento, uow.requiere_sesion())
        assert repositorio.contar() == 0


def test_aislamiento_entre_establecimientos(fabrica: sessionmaker[Session]) -> None:
    primero = _crear_establecimiento(fabrica, "Liceo A")
    segundo = _crear_establecimiento(fabrica, "Liceo B")

    with UnitOfWork(fabrica) as uow:
        RepositorioBase(AnioEscolar, uow.requiere_sesion(), Alcance(primero)).agregar(
            AnioEscolar(nombre="2026")
        )
        RepositorioBase(AnioEscolar, uow.requiere_sesion(), Alcance(segundo)).agregar(
            AnioEscolar(nombre="2026")
        )

    with UnitOfWork(fabrica) as uow:
        repositorio = RepositorioBase(AnioEscolar, uow.requiere_sesion(), Alcance(primero))
        anios = repositorio.listar()
        assert len(anios) == 1
        assert anios[0].establecimiento_id == primero
        assert repositorio.contar() == 1


def test_no_se_puede_escribir_fuera_del_alcance(fabrica: sessionmaker[Session]) -> None:
    primero = _crear_establecimiento(fabrica, "Liceo A")
    segundo = _crear_establecimiento(fabrica, "Liceo B")

    with UnitOfWork(fabrica) as uow, pytest.raises(AlcanceRequeridoError):
        RepositorioBase(AnioEscolar, uow.requiere_sesion(), Alcance(primero)).agregar(
            AnioEscolar(nombre="2026", establecimiento_id=segundo)
        )


def test_el_alcance_se_asigna_automaticamente(fabrica: sessionmaker[Session]) -> None:
    identificador = _crear_establecimiento(fabrica, "Liceo")

    with UnitOfWork(fabrica) as uow:
        anio = RepositorioBase(
            AnioEscolar, uow.requiere_sesion(), Alcance(identificador)
        ).agregar(AnioEscolar(nombre="2026"))
        assert anio.establecimiento_id == identificador


# --- transacción -----------------------------------------------------------


def test_el_unit_of_work_confirma(fabrica: sessionmaker[Session]) -> None:
    _crear_establecimiento(fabrica, "Liceo")

    with UnitOfWork(fabrica) as uow:
        assert RepositorioBase(Establecimiento, uow.requiere_sesion()).contar() == 1


def test_el_unit_of_work_revierte_ante_error(fabrica: sessionmaker[Session]) -> None:
    with pytest.raises(RuntimeError), UnitOfWork(fabrica) as uow:
        RepositorioBase(Establecimiento, uow.requiere_sesion()).agregar(
            Establecimiento(nombre="Temporal")
        )
        raise RuntimeError("fallo simulado")

    with UnitOfWork(fabrica) as uow:
        assert RepositorioBase(Establecimiento, uow.requiere_sesion()).contar() == 0


# --- tipos -----------------------------------------------------------------


def test_los_identificadores_son_uuid7() -> None:
    identificador = nuevo_id()
    assert uuid.UUID(identificador).version == 7


def test_los_identificadores_son_unicos_y_ordenables() -> None:
    generados = [nuevo_id() for _ in range(50)]
    assert len(set(generados)) == 50
    assert generados == sorted(generados)


def test_las_fechas_se_leen_en_utc(fabrica: sessionmaker[Session]) -> None:
    identificador = _crear_establecimiento(fabrica, "Liceo")

    with UnitOfWork(fabrica) as uow:
        recuperado = RepositorioBase(Establecimiento, uow.requiere_sesion()).obtener(
            identificador
        )
        assert recuperado is not None
        assert recuperado.creado_en.tzinfo is not None
        assert recuperado.creado_en.utcoffset() is not None
        assert recuperado.creado_en.utcoffset().total_seconds() == 0
