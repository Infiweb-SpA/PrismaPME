"""Pruebas del catálogo de estándares indicativos (T2.1)."""

from __future__ import annotations

from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from conftest import cabecera_de, crear_usuario_en_bd, fabrica_de
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select

from prismapme.application import pme
from prismapme.domain.pme import catalogo
from prismapme.domain.pme.catalogo import (
    CONTEOS_POR_SUBDIMENSION,
    DIMENSIONES,
    TOTAL_DIMENSIONES,
    TOTAL_ESTANDARES,
    TOTAL_SUBDIMENSIONES,
    validar_catalogo,
)
from prismapme.infrastructure.db.models import (
    DimensionEstandar,
    EstandarIndicativo,
    SubdimensionEstandar,
)
from prismapme.infrastructure.db.unit_of_work import UnitOfWork

RAIZ = Path(__file__).resolve().parent.parent


def _estandares_fuente() -> dict[str, tuple[str, int]]:
    return {
        codigo: (enunciado, pagina)
        for dimension in DIMENSIONES
        for subdimension in dimension.subdimensiones
        for codigo, enunciado, pagina in subdimension.estandares
    }


def _sembrar(cliente: TestClient) -> None:
    with UnitOfWork(fabrica_de(cliente)) as uow:
        pme.sembrar_catalogo(uow)


def test_el_catalogo_oficial_es_coherente() -> None:
    validar_catalogo()

    assert len(DIMENSIONES) == TOTAL_DIMENSIONES == 4
    subdimensiones = [s for d in DIMENSIONES for s in d.subdimensiones]
    assert len(subdimensiones) == TOTAL_SUBDIMENSIONES == 12
    assert {s.numero: len(s.estandares) for s in subdimensiones} == (
        CONTEOS_POR_SUBDIMENSION
    )

    estandares = _estandares_fuente()
    assert len(estandares) == TOTAL_ESTANDARES == 58
    assert estandares["1.1"][1] == 33
    assert estandares["8.2"][1] == 85
    assert "equidad de género" in estandares["8.2"][0]
    assert "27/2020" in catalogo.FUENTE_DOCUMENTO


def test_sembrar_catalogo_es_idempotente(cliente_bd: TestClient) -> None:
    _sembrar(cliente_bd)
    _sembrar(cliente_bd)

    with UnitOfWork(fabrica_de(cliente_bd)) as uow:
        sesion = uow.requiere_sesion()
        dimensiones = list(sesion.scalars(select(DimensionEstandar)))
        subdimensiones = list(sesion.scalars(select(SubdimensionEstandar)))
        estandares = list(sesion.scalars(select(EstandarIndicativo)))

    assert len(dimensiones) == 4
    assert len(subdimensiones) == 12
    assert len(estandares) == 58
    primero = next(e for e in estandares if e.codigo == "1.1")
    assert primero.fuente_documento == catalogo.FUENTE_DOCUMENTO
    assert primero.fuente_archivo == "docs/articles-207508_estandar.pdf"
    assert primero.fuente_pagina == 33


def test_la_api_devuelve_el_catalogo_completo(cliente_bd: TestClient) -> None:
    _sembrar(cliente_bd)

    respuesta = cliente_bd.get("/api/catalogo/estandares")

    assert respuesta.status_code == 200, respuesta.text
    cuerpo = respuesta.json()
    assert cuerpo["total_estandares"] == 58
    assert "27/2020" in cuerpo["fuente_documento"]
    assert len(cuerpo["dimensiones"]) == 4
    subdimensiones = [
        sub for dimension in cuerpo["dimensiones"] for sub in dimension["subdimensiones"]
    ]
    assert len(subdimensiones) == 12
    codigos = {
        estandar["codigo"]
        for subdimension in subdimensiones
        for estandar in subdimension["estandares"]
    }
    assert codigos == set(_estandares_fuente())


def test_detalle_de_estandar_y_404(cliente_bd: TestClient) -> None:
    _sembrar(cliente_bd)

    detalle = cliente_bd.get("/api/catalogo/estandares/8.2")
    assert detalle.status_code == 200, detalle.text
    cuerpo = detalle.json()
    assert cuerpo["subdimension"] == "Convivencia"
    assert cuerpo["dimension"] == "Formación y convivencia"
    assert cuerpo["fuente_pagina"] == 85
    assert "equidad de género" in cuerpo["enunciado"]

    assert cliente_bd.get("/api/catalogo/estandares/99.9").status_code == 404


@pytest.mark.parametrize(
    ("rol", "esperado"),
    [("UTP", 200), ("DIRECTOR", 200), ("DOCENTE", 403), ("PSICOSOCIAL", 403)],
)
def test_el_catalogo_exige_el_permiso_pme_leer(
    cliente_bd: TestClient, rol: str, esperado: int
) -> None:
    establecimiento = cliente_bd.post(
        "/api/establecimientos", json={"nombre": f"Liceo {rol}"}
    ).json()["id"]
    correo = f"{rol.lower()}.catalogo@liceo.cl"
    usuario = crear_usuario_en_bd(
        cliente_bd, nombre=rol.title(), correo=correo, clave="clave12345"
    )
    assert (
        cliente_bd.post(
            f"/api/establecimientos/{establecimiento}/usuarios/{usuario}/roles",
            json={"rol": rol},
        ).status_code
        == 204
    )
    cabecera = cabecera_de(cliente_bd, correo, "clave12345")

    respuesta = cliente_bd.get("/api/catalogo/estandares", headers=cabecera)

    assert respuesta.status_code == esperado


def test_la_migracion_carga_los_58_estandares(tmp_path: Path) -> None:
    url = f"sqlite:///{(tmp_path / 'catalogo.sqlite3').as_posix()}"
    configuracion = Config(str(RAIZ / "alembic.ini"))
    configuracion.set_main_option("script_location", str(RAIZ / "migrations"))
    configuracion.set_main_option("prepend_sys_path", str(RAIZ / "src"))
    configuracion.set_main_option("sqlalchemy.url", url)

    command.upgrade(configuracion, "head")

    motor = create_engine(url)
    try:
        with motor.connect() as conexion:
            dimensiones = conexion.execute(
                select(DimensionEstandar.numero, DimensionEstandar.nombre)
            ).all()
            subdimensiones = conexion.execute(
                select(SubdimensionEstandar.numero)
            ).all()
            filas = conexion.execute(
                select(
                    EstandarIndicativo.codigo,
                    EstandarIndicativo.enunciado,
                    EstandarIndicativo.fuente_pagina,
                )
            ).all()
    finally:
        motor.dispose()

    assert len(dimensiones) == 4
    assert len(subdimensiones) == 12
    cargados = {codigo: (enunciado, pagina) for codigo, enunciado, pagina in filas}
    assert cargados == _estandares_fuente()
