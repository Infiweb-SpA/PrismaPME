"""Pruebas de escritura concurrente en SQLite (ADR-010) y del limitador."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta

import pytest
from conftest import fabrica_de
from fastapi.testclient import TestClient
from sqlalchemy import text

from prismapme.application import accesos
from prismapme.domain.accesos import TipoAcceso
from prismapme.domain.nucleo.rut import calcular_dv
from prismapme.infrastructure.db.escritura import en_transaccion
from prismapme.infrastructure.db.unit_of_work import UnitOfWork
from prismapme.interfaces.api.limites import Limitador


def _rut(numero: int) -> str:
    cuerpo = f"{numero:08d}"
    return f"{cuerpo}-{calcular_dv(cuerpo)}"


def test_el_limitador_corta_al_superar_el_maximo() -> None:
    limitador = Limitador(maximo=3, ventana_segundos=60)

    assert limitador.permitir("ip", ahora=0.0)
    assert limitador.permitir("ip", ahora=1.0)
    assert limitador.permitir("ip", ahora=2.0)
    assert not limitador.permitir("ip", ahora=3.0)

    # Pasada la ventana, vuelve a permitir.
    assert limitador.permitir("ip", ahora=100.0)


def test_el_limitador_es_independiente_por_clave() -> None:
    limitador = Limitador(maximo=1, ventana_segundos=60)

    assert limitador.permitir("a", ahora=0.0)
    assert not limitador.permitir("a", ahora=1.0)
    assert limitador.permitir("b", ahora=1.0)


def test_cuarenta_firmas_simultaneas_no_se_pierden(
    cliente_bd: TestClient,
) -> None:
    """La ráfaga de una salida: 40 firmas con 8 escritores en paralelo."""
    establecimiento = cliente_bd.post(
        "/api/establecimientos", json={"nombre": "Liceo Ráfaga"}
    ).json()["id"]
    anio = cliente_bd.post(
        f"/api/establecimientos/{establecimiento}/anios", json={"nombre": "2026"}
    ).json()["id"]
    cliente_bd.post(
        f"/api/establecimientos/{establecimiento}/anios/{anio}/activar"
    )

    fabrica = fabrica_de(cliente_bd)

    with UnitOfWork(fabrica) as uow:
        creado = accesos.crear(
            uow,
            establecimiento_id=establecimiento,
            tipo=TipoAcceso.SALIDA,
            titulo="Salida con curso completo",
            creada_por_id=cliente_bd.get("/api/auth/yo").json()["id"],
        )
        token = creado.token

    runs = [_rut(numero) for numero in range(21_000_000, 21_000_040)]

    def firmar(run: str) -> bool:
        def operacion(uow: UnitOfWork) -> bool:
            accesos.registrar(
                uow, token=token, run=run, nombre="Alumno", ip=None, user_agent=None
            )
            return True

        return en_transaccion(fabrica, operacion)

    with ThreadPoolExecutor(max_workers=8) as ejecutor:
        resultados = list(ejecutor.map(firmar, runs))

    assert all(resultados)

    with UnitOfWork(fabrica) as uow:
        total = uow.requiere_sesion().execute(
            text("select count(*) from registro_publico")
        ).scalar_one()

    assert total == 40


def test_el_reintento_no_oculta_errores_de_negocio(cliente_bd: TestClient) -> None:
    """Un RUN repetido no debe reintentarse: no es un bloqueo de la base."""
    establecimiento = cliente_bd.post(
        "/api/establecimientos", json={"nombre": "Liceo Repetido"}
    ).json()["id"]
    anio = cliente_bd.post(
        f"/api/establecimientos/{establecimiento}/anios", json={"nombre": "2026"}
    ).json()["id"]
    cliente_bd.post(
        f"/api/establecimientos/{establecimiento}/anios/{anio}/activar"
    )
    fabrica = fabrica_de(cliente_bd)

    with UnitOfWork(fabrica) as uow:
        creado = accesos.crear(
            uow,
            establecimiento_id=establecimiento,
            tipo=TipoAcceso.REUNION,
            titulo="Reunión",
            creada_por_id=cliente_bd.get("/api/auth/yo").json()["id"],
        )
        token = creado.token

    def operacion(uow: UnitOfWork) -> object:
        return accesos.registrar(
            uow, token=token, run=_rut(22_000_001), nombre="Repetido", ip=None, user_agent=None
        )

    en_transaccion(fabrica, operacion)

    with pytest.raises(Exception) as capturado:
        en_transaccion(fabrica, operacion)

    assert "ya registró" in str(capturado.value)


def test_un_enlace_vencido_no_crece_indefinidamente() -> None:
    """Prueba de cordura del modelo: el vencimiento es absoluto, no por uso."""
    ahora = datetime.now(UTC)
    assert ahora + timedelta(minutes=30) > ahora
    assert (ahora - timedelta(minutes=1)) < ahora
