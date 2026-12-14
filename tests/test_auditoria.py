"""Pruebas de auditoría: registro, consulta, permisos e inmutabilidad (F1.4)."""

from __future__ import annotations

from datetime import date, timedelta

import pytest
from conftest import cabecera_de, crear_usuario_en_bd, fabrica_de
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

from prismapme.infrastructure.db.unit_of_work import UnitOfWork


def _establecimiento(cliente: TestClient, nombre: str = "Liceo Auditoría") -> str:
    respuesta = cliente.post("/api/establecimientos", json={"nombre": nombre})
    assert respuesta.status_code == 201, respuesta.text
    return str(respuesta.json()["id"])


def _auditoria(cliente: TestClient, establecimiento: str, **filtros: str) -> list[dict]:
    respuesta = cliente.get(
        "/api/auditoria", params={"establecimiento_id": establecimiento, **filtros}
    )
    assert respuesta.status_code == 200, respuesta.text
    return respuesta.json()


def test_crear_establecimiento_queda_auditado(cliente_bd: TestClient) -> None:
    establecimiento = _establecimiento(cliente_bd)

    registros = _auditoria(cliente_bd, establecimiento)

    creados = [r for r in registros if r["accion"] == "establecimiento.creado"]
    assert len(creados) == 1
    assert creados[0]["entidad"] == "establecimiento"
    assert creados[0]["usuario_id"] is not None
    assert creados[0]["ip"] is not None
    assert creados[0]["request_id"]


def test_operaciones_del_anio_quedan_auditadas(cliente_bd: TestClient) -> None:
    establecimiento = _establecimiento(cliente_bd)
    anio = cliente_bd.post(
        f"/api/establecimientos/{establecimiento}/anios",
        json={"nombre": "2026", "fecha_inicio": str(date(2026, 3, 1))},
    ).json()
    base = f"/api/establecimientos/{establecimiento}/anios/{anio['id']}"
    cliente_bd.post(f"{base}/activar")
    cliente_bd.post(f"{base}/cerrar")

    acciones = {r["accion"] for r in _auditoria(cliente_bd, establecimiento)}

    assert {"anio.creado", "anio.activado", "anio.cerrado"} <= acciones


def test_asignar_rol_queda_auditado(cliente_bd: TestClient) -> None:
    establecimiento = _establecimiento(cliente_bd)
    usuario = crear_usuario_en_bd(
        cliente_bd, nombre="Docente", correo="aud@liceo.cl", clave="auditoria123"
    )

    cliente_bd.post(
        f"/api/establecimientos/{establecimiento}/usuarios/{usuario}/roles",
        json={"rol": "DOCENTE"},
    )

    registros = _auditoria(cliente_bd, establecimiento)
    asignados = [r for r in registros if r["accion"] == "rol.asignado"]
    assert len(asignados) == 1
    assert asignados[0]["detalle"]["rol"] == "DOCENTE"


def test_login_exitoso_y_fallido_quedan_registrados(cliente_bd: TestClient) -> None:
    cliente_bd.post(
        "/api/auth/login", json={"correo": "director@liceo.cl", "clave": "mala"}
    )

    with UnitOfWork(fabrica_de(cliente_bd)) as uow:
        acciones = set(
            uow.requiere_sesion().execute(text("select accion from audit_logs")).scalars()
        )

    assert "sesion.iniciada" in acciones
    assert "sesion.fallida" in acciones


def test_logout_queda_registrado(cliente_bd: TestClient) -> None:
    tokens = cliente_bd.post(
        "/api/auth/login", json={"correo": "director@liceo.cl", "clave": "demo1234"}
    ).json()

    cliente_bd.post("/api/auth/logout", json={"refresh_token": tokens["refresh_token"]})

    with UnitOfWork(fabrica_de(cliente_bd)) as uow:
        acciones = set(
            uow.requiere_sesion().execute(text("select accion from audit_logs")).scalars()
        )

    assert "sesion.cerrada" in acciones


def test_filtros_por_entidad_y_accion(cliente_bd: TestClient) -> None:
    establecimiento = _establecimiento(cliente_bd)
    cliente_bd.post(
        f"/api/establecimientos/{establecimiento}/anios", json={"nombre": "2026"}
    )

    por_entidad = _auditoria(cliente_bd, establecimiento, entidad="anio_escolar")
    por_accion = _auditoria(cliente_bd, establecimiento, accion="anio.creado")

    assert por_entidad and all(r["entidad"] == "anio_escolar" for r in por_entidad)
    assert por_accion and all(r["accion"] == "anio.creado" for r in por_accion)


def test_filtro_por_fecha_excluye_lo_viejo(cliente_bd: TestClient) -> None:
    establecimiento = _establecimiento(cliente_bd)

    futuro = (date.today() + timedelta(days=1)).isoformat()
    registros = cliente_bd.get(
        "/api/auditoria",
        params={"establecimiento_id": establecimiento, "desde": f"{futuro}T00:00:00Z"},
    ).json()

    assert registros == []


def test_consultar_auditoria_exige_permiso(cliente_bd: TestClient) -> None:
    establecimiento = _establecimiento(cliente_bd)
    usuario = crear_usuario_en_bd(
        cliente_bd, nombre="Docente", correo="sinlee@liceo.cl", clave="sinleer123"
    )
    cliente_bd.post(
        f"/api/establecimientos/{establecimiento}/usuarios/{usuario}/roles",
        json={"rol": "DOCENTE"},
    )
    cabecera = cabecera_de(cliente_bd, "sinlee@liceo.cl", "sinleer123")

    respuesta = cliente_bd.get(
        "/api/auditoria",
        params={"establecimiento_id": establecimiento},
        headers=cabecera,
    )

    assert respuesta.status_code == 403


def test_establecimiento_inexistente_devuelve_404(cliente_bd: TestClient) -> None:
    respuesta = cliente_bd.get(
        "/api/auditoria", params={"establecimiento_id": "no-existe"}
    )

    assert respuesta.status_code == 404


def test_establecimiento_id_es_obligatorio(cliente_bd: TestClient) -> None:
    respuesta = cliente_bd.get("/api/auditoria")

    assert respuesta.status_code == 422


def test_el_registro_no_se_puede_modificar(cliente_bd: TestClient) -> None:
    establecimiento = _establecimiento(cliente_bd)

    with (
        pytest.raises(IntegrityError, match="append-only"),
        UnitOfWork(fabrica_de(cliente_bd)) as uow,
    ):
        uow.requiere_sesion().execute(
            text(
                "update audit_logs set accion = 'alterado' "
                "where establecimiento_id = :id"
            ),
            {"id": establecimiento},
        )

def test_el_registro_no_se_puede_borrar(cliente_bd: TestClient) -> None:
    establecimiento = _establecimiento(cliente_bd)

    with (
        pytest.raises(IntegrityError, match="append-only"),
        UnitOfWork(fabrica_de(cliente_bd)) as uow,
    ):
        uow.requiere_sesion().execute(text("delete from audit_logs"))

    # El registro sigue ahí después del intento.
    with UnitOfWork(fabrica_de(cliente_bd)) as uow:
        total = uow.requiere_sesion().execute(
            text(
                "select count(*) from audit_logs where establecimiento_id = :id"
            ),
            {"id": establecimiento},
        ).scalar_one()

    assert total >= 1
