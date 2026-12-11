"""Pruebas de respaldo y restauración: el DoD de F0.7.

Un respaldo que nunca se restauró no está probado. Aquí se crea una base con
datos, se respalda, se restaura en una carpeta limpia y se comprueba que los
datos son los mismos.
"""

from __future__ import annotations

import hashlib
import sqlite3
from collections.abc import Iterator
from contextlib import closing
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
from sqlalchemy import Engine
from sqlalchemy.orm import Session, sessionmaker

from prismapme.infrastructure.db import models  # noqa: F401  (registra las tablas)
from prismapme.infrastructure.db.base import Base
from prismapme.infrastructure.db.engine import crear_fabrica_de_sesiones, crear_motor
from prismapme.infrastructure.db.models import Establecimiento
from prismapme.infrastructure.db.repository import RepositorioBase
from prismapme.infrastructure.db.respaldos import (
    ErrorRespaldo,
    respaldar,
    restaurar,
    ruta_desde_url,
    verificar,
)
from prismapme.infrastructure.db.unit_of_work import UnitOfWork

NOMBRES = ("Liceo A", "Liceo B")


@pytest.fixture
def base(tmp_path: Path) -> Iterator[tuple[Path, sessionmaker[Session], Engine]]:
    ruta = tmp_path / "datos" / "prismapme.sqlite3"
    ruta.parent.mkdir(parents=True)
    motor = crear_motor(f"sqlite:///{ruta.as_posix()}")
    Base.metadata.create_all(motor)
    fabrica = crear_fabrica_de_sesiones(motor)

    with UnitOfWork(fabrica) as uow:
        repositorio = RepositorioBase(Establecimiento, uow.requiere_sesion())
        for nombre in NOMBRES:
            repositorio.agregar(Establecimiento(nombre=nombre))

    yield ruta, fabrica, motor
    motor.dispose()


def _nombres(ruta: Path) -> set[str]:
    with closing(sqlite3.connect(str(ruta))) as conexion:
        return {fila[0] for fila in conexion.execute("select nombre from establecimiento")}


# --- respaldo --------------------------------------------------------------


def test_respaldo_verificado(
    base: tuple[Path, sessionmaker[Session], Engine], tmp_path: Path
) -> None:
    ruta, _, _ = base

    resultado = respaldar(ruta, tmp_path / "respaldos")

    assert resultado.ruta.exists()
    assert resultado.checksum == hashlib.sha256(resultado.ruta.read_bytes()).hexdigest()
    assert resultado.ruta.with_name(resultado.ruta.name + ".sha256").exists()
    assert "establecimiento" in resultado.tablas


def test_respaldo_de_base_inexistente_falla(tmp_path: Path) -> None:
    with pytest.raises(ErrorRespaldo, match="No existe"):
        respaldar(tmp_path / "no-existe.sqlite3", tmp_path / "respaldos")


def test_solo_se_respalda_sqlite(tmp_path: Path) -> None:
    with pytest.raises(ErrorRespaldo, match="SQLite"):
        ruta_desde_url("postgresql://usuario:clave@servidor/base")

    with pytest.raises(ErrorRespaldo, match="memoria"):
        ruta_desde_url("sqlite:///:memory:")


def test_conserva_solo_los_ultimos(
    base: tuple[Path, sessionmaker[Session], Engine], tmp_path: Path
) -> None:
    ruta, _, _ = base
    inicio = datetime(2026, 12, 9, 12, 0, tzinfo=UTC)

    for minuto in range(5):
        respaldar(
            ruta,
            tmp_path / "respaldos",
            conservar=3,
            ahora=inicio + timedelta(minutes=minuto),
        )

    archivos = sorted((tmp_path / "respaldos").glob("*.sqlite3"))
    assert len(archivos) == 3
    assert len(list((tmp_path / "respaldos").glob("*.sha256"))) == 3


# --- restauración ----------------------------------------------------------


def test_restauracion_recupera_los_datos(
    base: tuple[Path, sessionmaker[Session], Engine], tmp_path: Path
) -> None:
    ruta, _, _ = base
    resultado = respaldar(ruta, tmp_path / "respaldos")

    limpia = tmp_path / "restaurada" / "prismapme.sqlite3"
    restaurar(resultado.ruta, limpia)

    assert _nombres(limpia) == set(NOMBRES)


def test_restauracion_rechaza_sobrescribir_sin_forzar(
    base: tuple[Path, sessionmaker[Session], Engine], tmp_path: Path
) -> None:
    ruta, _, _ = base
    resultado = respaldar(ruta, tmp_path / "respaldos")

    destino = tmp_path / "destino.sqlite3"
    destino.write_bytes(b"datos que no se deben perder")

    with pytest.raises(ErrorRespaldo, match="ya existe"):
        restaurar(resultado.ruta, destino)

    assert destino.read_bytes() == b"datos que no se deben perder"


def test_restauracion_con_forzar_limpia_el_wal_anterior(
    base: tuple[Path, sessionmaker[Session], Engine], tmp_path: Path
) -> None:
    ruta, _, _ = base
    resultado = respaldar(ruta, tmp_path / "respaldos")

    destino = tmp_path / "en_uso" / "prismapme.sqlite3"
    destino.parent.mkdir()
    destino.write_bytes(b"basura")
    wal = destino.with_name(destino.name + "-wal")
    wal.write_bytes(b"wal huerfano")

    restaurar(resultado.ruta, destino, forzar=True)

    assert not wal.exists()
    assert _nombres(destino) == set(NOMBRES)


# --- integridad ------------------------------------------------------------


def test_checksum_alterado_se_rechaza(
    base: tuple[Path, sessionmaker[Session], Engine], tmp_path: Path
) -> None:
    ruta, _, _ = base
    resultado = respaldar(ruta, tmp_path / "respaldos")
    resultado.ruta.with_name(resultado.ruta.name + ".sha256").write_text(
        f"{'0' * 64}  {resultado.ruta.name}\n", encoding="utf-8"
    )

    with pytest.raises(ErrorRespaldo, match="checksum"):
        verificar(resultado.ruta)

    with pytest.raises(ErrorRespaldo, match="checksum"):
        restaurar(resultado.ruta, tmp_path / "salida.sqlite3")


def test_respaldo_sin_checksum_se_rechaza(
    base: tuple[Path, sessionmaker[Session], Engine], tmp_path: Path
) -> None:
    ruta, _, _ = base
    resultado = respaldar(ruta, tmp_path / "respaldos")
    resultado.ruta.with_name(resultado.ruta.name + ".sha256").unlink()

    with pytest.raises(ErrorRespaldo, match="checksum"):
        verificar(resultado.ruta)


def test_archivo_corrupto_falla_en_integridad(tmp_path: Path) -> None:
    corrupto = tmp_path / "corrupto.sqlite3"
    corrupto.write_bytes(b"esto no es una base de datos")
    checksum = hashlib.sha256(corrupto.read_bytes()).hexdigest()
    corrupto.with_name(corrupto.name + ".sha256").write_text(
        f"{checksum}  {corrupto.name}\n", encoding="utf-8"
    )

    with pytest.raises(ErrorRespaldo):
        restaurar(corrupto, tmp_path / "salida.sqlite3")
