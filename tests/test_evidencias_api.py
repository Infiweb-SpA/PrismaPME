"""Pruebas de evidencia de firma: huella, inmutabilidad y verificación (F1.7)."""

from __future__ import annotations

import re
from datetime import datetime

import pytest
from conftest import crear_usuario_en_bd, fabrica_de
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

from prismapme.application import accesos, evidencias
from prismapme.domain.firmas import MetodoFirma
from prismapme.domain.nucleo.rut import calcular_dv
from prismapme.errores import Conflicto
from prismapme.infrastructure.db.unit_of_work import UnitOfWork
from prismapme.infrastructure.security.tokens import hash_refresh_token

RUT_VALIDO = "12345678-5"
AGENTE = "Mozilla/5.0 (Linux; Android 14) PrismaPME-Test"


def _rut(numero: int) -> str:
    cuerpo = f"{numero:08d}"
    return f"{cuerpo}-{calcular_dv(cuerpo)}"


def _preparar(cliente: TestClient) -> str:
    establecimiento = cliente.post(
        "/api/establecimientos", json={"nombre": "Liceo Evidencias"}
    ).json()["id"]
    anio = cliente.post(
        f"/api/establecimientos/{establecimiento}/anios", json={"nombre": "2026"}
    ).json()["id"]
    activar = cliente.post(
        f"/api/establecimientos/{establecimiento}/anios/{anio}/activar"
    )
    assert activar.status_code == 200, activar.text
    return establecimiento


def _crear_acceso(cliente: TestClient, establecimiento: str) -> dict:
    respuesta = cliente.post(
        f"/api/establecimientos/{establecimiento}/accesos",
        json={"tipo": "SALIDA", "titulo": "Salida al museo"},
    )
    assert respuesta.status_code == 201, respuesta.text
    return respuesta.json()


def _firmar(
    cliente: TestClient,
    token: str,
    *,
    run: str = RUT_VALIDO,
    nombre: str = "Ana Pérez",
) -> dict:
    respuesta = cliente.post(
        f"/api/publico/{token}/registros",
        json={"run": run, "nombre": nombre},
        headers={"User-Agent": AGENTE},
    )
    assert respuesta.status_code == 201, respuesta.text
    return respuesta.json()


def _contar_evidencias(cliente: TestClient) -> int:
    with UnitOfWork(fabrica_de(cliente)) as uow:
        return int(
            uow.requiere_sesion()
            .execute(text("select count(*) from evidencia_firma"))
            .scalar_one()
        )


# --- creación de la evidencia ---------------------------------------------


def test_la_firma_deja_evidencia_con_todos_los_campos(
    cliente_bd: TestClient,
) -> None:
    establecimiento = _preparar(cliente_bd)
    acceso = _crear_acceso(cliente_bd, establecimiento)

    firma = _firmar(cliente_bd, acceso["token"])

    comprobante = firma["evidencia"]
    assert re.fullmatch(r"[0-9a-f]{64}", comprobante["hash_sha256"])
    assert comprobante["metodo"] == "ENLACE"
    assert comprobante["firmado_en"] == firma["creado_en"]
    assert datetime.fromisoformat(
        comprobante["firmado_en"].replace("Z", "+00:00")
    ).tzinfo is not None

    with UnitOfWork(fabrica_de(cliente_bd)) as uow:
        fila = (
            uow.requiere_sesion()
            .execute(
                text(
                    "select run, metodo, version_huella, hash_sha256, token_hash, "
                    "ip, dispositivo, firmado_en from evidencia_firma "
                    "where id = :id"
                ),
                {"id": comprobante["id"]},
            )
            .mappings()
            .one()
        )
        token_guardado = uow.requiere_sesion().execute(
            text("select token_hash from sesion_publica where id = :id"),
            {"id": acceso["id"]},
        ).scalar_one()

    assert fila["run"] == RUT_VALIDO
    assert fila["metodo"] == "ENLACE"
    assert fila["version_huella"] == "1"
    assert fila["hash_sha256"] == comprobante["hash_sha256"]
    assert fila["token_hash"] == token_guardado == hash_refresh_token(acceso["token"])
    assert fila["ip"] == "testclient"
    assert fila["dispositivo"] == AGENTE


def test_la_evidencia_no_guarda_el_token_en_claro(cliente_bd: TestClient) -> None:
    establecimiento = _preparar(cliente_bd)
    acceso = _crear_acceso(cliente_bd, establecimiento)
    _firmar(cliente_bd, acceso["token"])

    with UnitOfWork(fabrica_de(cliente_bd)) as uow:
        fila = (
            uow.requiere_sesion()
            .execute(text("select * from evidencia_firma"))
            .mappings()
            .one()
        )

    assert acceso["token"] not in str(dict(fila))


def test_una_firma_rechazada_no_deja_evidencia(cliente_bd: TestClient) -> None:
    establecimiento = _preparar(cliente_bd)
    acceso = _crear_acceso(cliente_bd, establecimiento)
    _firmar(cliente_bd, acceso["token"])

    repetida = cliente_bd.post(
        f"/api/publico/{acceso['token']}/registros",
        json={"run": RUT_VALIDO, "nombre": "Ana Pérez"},
    )

    assert repetida.status_code == 409
    assert _contar_evidencias(cliente_bd) == 1


def test_dos_firmas_generan_huellas_distintas(cliente_bd: TestClient) -> None:
    establecimiento = _preparar(cliente_bd)
    acceso = _crear_acceso(cliente_bd, establecimiento)

    primera = _firmar(cliente_bd, acceso["token"], run=_rut(20_000_001))
    segunda = _firmar(
        cliente_bd, acceso["token"], run=_rut(20_000_002), nombre="Bruno Soto"
    )

    assert (
        primera["evidencia"]["hash_sha256"] != segunda["evidencia"]["hash_sha256"]
    )


def test_la_firma_presencial_queda_como_pantalla(cliente_bd: TestClient) -> None:
    establecimiento = _preparar(cliente_bd)
    acceso = _crear_acceso(cliente_bd, establecimiento)

    with UnitOfWork(fabrica_de(cliente_bd)) as uow:
        firma = accesos.registrar_presencial(
            uow,
            establecimiento_id=establecimiento,
            sesion_id=acceso["id"],
            run=RUT_VALIDO,
            nombre="Ana Pérez",
            ip="10.0.0.9",
            user_agent="Pantalla de la sala",
        )
        evidencia_id = firma.evidencia.id

    with UnitOfWork(fabrica_de(cliente_bd)) as uow:
        verificacion = evidencias.por_id(uow, evidencia_id)

    assert verificacion.evidencia.metodo is MetodoFirma.PANTALLA
    assert verificacion.evidencia.ip == "10.0.0.9"
    assert verificacion.evidencia.dispositivo == "Pantalla de la sala"
    assert verificacion.integra is True


def test_la_firma_presencial_respeta_el_cierre(cliente_bd: TestClient) -> None:
    establecimiento = _preparar(cliente_bd)
    acceso = _crear_acceso(cliente_bd, establecimiento)
    cerrar = cliente_bd.post(
        f"/api/establecimientos/{establecimiento}/accesos/{acceso['id']}/cerrar"
    )
    assert cerrar.status_code == 200

    with (
        pytest.raises(Conflicto, match="cerrada"),
        UnitOfWork(fabrica_de(cliente_bd)) as uow,
    ):
        accesos.registrar_presencial(
            uow,
            establecimiento_id=establecimiento,
            sesion_id=acceso["id"],
            run=RUT_VALIDO,
            nombre="Ana Pérez",
        )


# --- inmutabilidad ---------------------------------------------------------


def test_la_evidencia_no_se_puede_modificar(cliente_bd: TestClient) -> None:
    establecimiento = _preparar(cliente_bd)
    acceso = _crear_acceso(cliente_bd, establecimiento)
    _firmar(cliente_bd, acceso["token"])

    with (
        pytest.raises(IntegrityError, match="append-only"),
        UnitOfWork(fabrica_de(cliente_bd)) as uow,
    ):
        uow.requiere_sesion().execute(
            text("update evidencia_firma set run = '11111111-1'")
        )


def test_la_evidencia_no_se_puede_borrar(cliente_bd: TestClient) -> None:
    establecimiento = _preparar(cliente_bd)
    acceso = _crear_acceso(cliente_bd, establecimiento)
    _firmar(cliente_bd, acceso["token"])

    with (
        pytest.raises(IntegrityError, match="append-only"),
        UnitOfWork(fabrica_de(cliente_bd)) as uow,
    ):
        uow.requiere_sesion().execute(text("delete from evidencia_firma"))

    assert _contar_evidencias(cliente_bd) == 1


# --- comprobante público y verificación -----------------------------------


def test_el_comprobante_publico_verifica_la_huella(cliente_bd: TestClient) -> None:
    establecimiento = _preparar(cliente_bd)
    acceso = _crear_acceso(cliente_bd, establecimiento)
    comprobante = _firmar(cliente_bd, acceso["token"])["evidencia"]

    respuesta = cliente_bd.get(f"/api/publico/evidencias/{comprobante['id']}")

    assert respuesta.status_code == 200, respuesta.text
    cuerpo = respuesta.json()
    assert cuerpo["integra"] is True
    assert cuerpo["hash_sha256"] == comprobante["hash_sha256"]
    assert cuerpo["run"] == RUT_VALIDO
    assert cuerpo["titulo"] == "Salida al museo"
    assert cuerpo["establecimiento"] == "Liceo Evidencias"
    assert cuerpo["metodo"] == "ENLACE"


def test_comprobante_inexistente_devuelve_404(cliente_bd: TestClient) -> None:
    assert (
        cliente_bd.get("/api/publico/evidencias/no-existe").status_code == 404
    )


def test_la_verificacion_detecta_un_registro_manipulado(
    cliente_bd: TestClient,
) -> None:
    establecimiento = _preparar(cliente_bd)
    acceso = _crear_acceso(cliente_bd, establecimiento)
    firma = _firmar(cliente_bd, acceso["token"])

    with UnitOfWork(fabrica_de(cliente_bd)) as uow:
        uow.requiere_sesion().execute(
            text("update registro_publico set nombre = 'Otra Persona' where id = :id"),
            {"id": firma["id"]},
        )

    publica = cliente_bd.get(f"/api/publico/evidencias/{firma['evidencia']['id']}")
    assert publica.json()["integra"] is False

    administracion = cliente_bd.get(
        f"/api/establecimientos/{establecimiento}/evidencias/"
        f"{firma['evidencia']['id']}"
    )
    assert administracion.status_code == 200
    assert administracion.json()["integra"] is False


def test_la_verificacion_detecta_una_actividad_manipulada(
    cliente_bd: TestClient,
) -> None:
    establecimiento = _preparar(cliente_bd)
    acceso = _crear_acceso(cliente_bd, establecimiento)
    comprobante = _firmar(cliente_bd, acceso["token"])["evidencia"]

    with UnitOfWork(fabrica_de(cliente_bd)) as uow:
        uow.requiere_sesion().execute(
            text("update sesion_publica set titulo = 'Otro título' where id = :id"),
            {"id": acceso["id"]},
        )

    respuesta = cliente_bd.get(f"/api/publico/evidencias/{comprobante['id']}")

    assert respuesta.json()["integra"] is False


# --- vista administrativa --------------------------------------------------


def test_el_listado_de_registros_incluye_la_evidencia(
    cliente_bd: TestClient,
) -> None:
    establecimiento = _preparar(cliente_bd)
    acceso = _crear_acceso(cliente_bd, establecimiento)
    comprobante = _firmar(cliente_bd, acceso["token"])["evidencia"]

    registros = cliente_bd.get(
        f"/api/establecimientos/{establecimiento}/accesos/{acceso['id']}/registros"
    ).json()

    assert registros[0]["evidencia"]["id"] == comprobante["id"]
    assert registros[0]["evidencia"]["integra"] is True

    evidencias = cliente_bd.get(
        f"/api/establecimientos/{establecimiento}/accesos/{acceso['id']}/evidencias"
    ).json()

    assert len(evidencias) == 1
    assert evidencias[0]["hash_sha256"] == comprobante["hash_sha256"]
    assert evidencias[0]["integra"] is True


def test_la_verificacion_en_lote_cubre_varias_firmas(cliente_bd: TestClient) -> None:
    establecimiento = _preparar(cliente_bd)
    acceso = _crear_acceso(cliente_bd, establecimiento)
    for numero in range(20_000_001, 20_000_004):
        _firmar(cliente_bd, acceso["token"], run=_rut(numero), nombre=f"Alumno {numero}")

    listado = cliente_bd.get(
        f"/api/establecimientos/{establecimiento}/accesos/{acceso['id']}/evidencias"
    ).json()

    assert len(listado) == 3
    assert all(evidencia["integra"] for evidencia in listado)

    with UnitOfWork(fabrica_de(cliente_bd)) as uow:
        todas = evidencias.listar_todas(uow, establecimiento_id=establecimiento)

    assert len(todas) == 3
    assert all(verificacion.integra for verificacion in todas)


def test_listar_todas_detecta_una_alteracion(cliente_bd: TestClient) -> None:
    establecimiento = _preparar(cliente_bd)
    acceso = _crear_acceso(cliente_bd, establecimiento)
    firma = _firmar(cliente_bd, acceso["token"])

    with UnitOfWork(fabrica_de(cliente_bd)) as uow:
        uow.requiere_sesion().execute(
            text("update registro_publico set nombre = 'Otra Persona' where id = :id"),
            {"id": firma["id"]},
        )

    with UnitOfWork(fabrica_de(cliente_bd)) as uow:
        todas = evidencias.listar_todas(uow, establecimiento_id=establecimiento)

    assert [verificacion.integra for verificacion in todas] == [False]


def test_la_evidencia_sobrevive_al_cierre_del_enlace(
    cliente_bd: TestClient,
) -> None:
    establecimiento = _preparar(cliente_bd)
    acceso = _crear_acceso(cliente_bd, establecimiento)
    comprobante = _firmar(cliente_bd, acceso["token"])["evidencia"]

    cerrar = cliente_bd.post(
        f"/api/establecimientos/{establecimiento}/accesos/{acceso['id']}/cerrar"
    )
    assert cerrar.status_code == 200

    respuesta = cliente_bd.get(f"/api/publico/evidencias/{comprobante['id']}")

    assert respuesta.status_code == 200
    assert respuesta.json()["integra"] is True


def test_verificar_exige_permiso_de_lectura(cliente_bd: TestClient) -> None:
    establecimiento = _preparar(cliente_bd)
    acceso = _crear_acceso(cliente_bd, establecimiento)
    comprobante = _firmar(cliente_bd, acceso["token"])["evidencia"]
    crear_usuario_en_bd(
        cliente_bd, nombre="Sin Rol", correo="sinrol@liceo.cl", clave="sinrol123"
    )
    ingreso = cliente_bd.post(
        "/api/auth/login",
        json={"correo": "sinrol@liceo.cl", "clave": "sinrol123"},
    )
    cabecera = {"Authorization": f"Bearer {ingreso.json()['access_token']}"}

    respuesta = cliente_bd.get(
        f"/api/establecimientos/{establecimiento}/evidencias/{comprobante['id']}",
        headers=cabecera,
    )

    assert respuesta.status_code == 403


def test_la_evidencia_de_otro_establecimiento_no_se_ve(
    cliente_bd: TestClient,
) -> None:
    a = _preparar(cliente_bd)
    b = _preparar(cliente_bd)
    acceso = _crear_acceso(cliente_bd, a)
    comprobante = _firmar(cliente_bd, acceso["token"])["evidencia"]

    director = cliente_bd.get("/api/auth/yo").json()["id"]
    asignar = cliente_bd.post(
        f"/api/establecimientos/{b}/usuarios/{director}/roles",
        json={"rol": "SOSTENEDOR"},
    )
    assert asignar.status_code == 204, asignar.text

    propia = cliente_bd.get(
        f"/api/establecimientos/{a}/evidencias/{comprobante['id']}"
    )
    ajena = cliente_bd.get(
        f"/api/establecimientos/{b}/evidencias/{comprobante['id']}"
    )

    assert propia.status_code == 200
    assert ajena.status_code == 404


def test_verificar_evidencia_inexistente_devuelve_404(
    cliente_bd: TestClient,
) -> None:
    establecimiento = _preparar(cliente_bd)

    respuesta = cliente_bd.get(
        f"/api/establecimientos/{establecimiento}/evidencias/no-existe"
    )

    assert respuesta.status_code == 404


def test_la_actividad_explica_el_alcance_de_la_firma(
    cliente_bd: TestClient,
) -> None:
    establecimiento = _preparar(cliente_bd)
    acceso = _crear_acceso(cliente_bd, establecimiento)

    actividad = cliente_bd.get(f"/api/publico/{acceso['token']}").json()

    assert "evidencia interna" in actividad["alcance_firma"]
    assert "No es una firma electrónica avanzada" in actividad["alcance_firma"]
