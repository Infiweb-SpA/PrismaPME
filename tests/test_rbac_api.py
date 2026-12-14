"""Pruebas del motor RBAC: denegación por defecto y aislamiento por establecimiento."""

from __future__ import annotations

from conftest import cabecera_de, crear_usuario_en_bd
from fastapi.testclient import TestClient

ADMIN = "director@liceo.cl"
CLAVE_ADMIN = "demo1234"
DOCENTE = "docente@liceo.cl"
CLAVE_DOCENTE = "docente123"


def _crear_establecimiento(cliente: TestClient, nombre: str) -> str:
    respuesta = cliente.post("/api/establecimientos", json={"nombre": nombre})
    assert respuesta.status_code == 201, respuesta.text
    return str(respuesta.json()["id"])


def _asignar(cliente: TestClient, establecimiento: str, usuario: str, rol: str) -> None:
    respuesta = cliente.post(
        f"/api/establecimientos/{establecimiento}/usuarios/{usuario}/roles",
        json={"rol": rol},
    )
    assert respuesta.status_code == 204, respuesta.text


def test_usuario_sin_rol_no_puede_listar(cliente_bd: TestClient) -> None:
    crear_usuario_en_bd(
        cliente_bd, nombre="Sin Rol", correo="sinrol@liceo.cl", clave="sinrol123"
    )
    cabecera = cabecera_de(cliente_bd, "sinrol@liceo.cl", "sinrol123")

    respuesta = cliente_bd.get("/api/establecimientos", headers=cabecera)

    assert respuesta.status_code == 403
    assert respuesta.json()["title"] == "Acceso denegado"


def test_el_rol_docente_lee_pero_no_crea(cliente_bd: TestClient) -> None:
    establecimiento = _crear_establecimiento(cliente_bd, "Liceo A")
    usuario = crear_usuario_en_bd(
        cliente_bd, nombre="Docente", correo=DOCENTE, clave=CLAVE_DOCENTE
    )
    _asignar(cliente_bd, establecimiento, usuario, "DOCENTE")

    cabecera = cabecera_de(cliente_bd, DOCENTE, CLAVE_DOCENTE)

    listado = cliente_bd.get("/api/establecimientos", headers=cabecera)
    assert listado.status_code == 200
    assert establecimiento in [fila["id"] for fila in listado.json()]

    assert cliente_bd.post(
        "/api/establecimientos", json={"nombre": "Otro"}, headers=cabecera
    ).status_code == 403
    assert cliente_bd.post(
        f"/api/establecimientos/{establecimiento}/anios",
        json={"nombre": "2026"},
        headers=cabecera,
    ).status_code == 403


def test_aislamiento_entre_establecimientos(cliente_bd: TestClient) -> None:
    a = _crear_establecimiento(cliente_bd, "Liceo A")
    b = _crear_establecimiento(cliente_bd, "Liceo B")
    usuario = crear_usuario_en_bd(
        cliente_bd, nombre="Docente", correo=DOCENTE, clave=CLAVE_DOCENTE
    )
    _asignar(cliente_bd, a, usuario, "DOCENTE")
    cabecera = cabecera_de(cliente_bd, DOCENTE, CLAVE_DOCENTE)

    assert cliente_bd.get(
        f"/api/establecimientos/{a}/anios", headers=cabecera
    ).status_code == 200

    ajeno = cliente_bd.get(f"/api/establecimientos/{b}/anios", headers=cabecera)
    assert ajeno.status_code == 403

    listado = cliente_bd.get("/api/establecimientos", headers=cabecera)
    ids = [fila["id"] for fila in listado.json()]
    assert a in ids
    assert b not in ids


def test_solo_quien_administra_usuarios_puede_asignar_roles(
    cliente_bd: TestClient,
) -> None:
    a = _crear_establecimiento(cliente_bd, "Liceo A")
    docente = crear_usuario_en_bd(
        cliente_bd, nombre="Docente", correo=DOCENTE, clave=CLAVE_DOCENTE
    )
    otro = crear_usuario_en_bd(
        cliente_bd, nombre="Otro", correo="otro@liceo.cl", clave="otro12345"
    )
    _asignar(cliente_bd, a, docente, "DOCENTE")

    cabecera = cabecera_de(cliente_bd, DOCENTE, CLAVE_DOCENTE)
    intento = cliente_bd.post(
        f"/api/establecimientos/{a}/usuarios/{otro}/roles",
        json={"rol": "DIRECTOR"},
        headers=cabecera,
    )
    assert intento.status_code == 403

    # El Sostenedor sí puede.
    _asignar(cliente_bd, a, otro, "UTP")

    listado = cliente_bd.get(f"/api/establecimientos/{a}/usuarios")
    assert listado.status_code == 200
    roles = {fila["rol"] for fila in listado.json()}
    assert {"DOCENTE", "UTP"} <= roles


def test_crear_establecimiento_deja_al_creador_como_sostenedor(
    cliente_bd: TestClient,
) -> None:
    nuevo = _crear_establecimiento(cliente_bd, "Liceo Nuevo")

    asignaciones = cliente_bd.get(f"/api/establecimientos/{nuevo}/usuarios")

    assert asignaciones.status_code == 200
    filas = asignaciones.json()
    assert len(filas) == 1
    assert filas[0]["correo"] == ADMIN
    assert filas[0]["rol"] == "SOSTENEDOR"


def test_revocar_rol_quita_el_acceso(cliente_bd: TestClient) -> None:
    a = _crear_establecimiento(cliente_bd, "Liceo A")
    usuario = crear_usuario_en_bd(
        cliente_bd, nombre="Docente", correo=DOCENTE, clave=CLAVE_DOCENTE
    )
    _asignar(cliente_bd, a, usuario, "DOCENTE")
    cabecera = cabecera_de(cliente_bd, DOCENTE, CLAVE_DOCENTE)

    assert cliente_bd.get(
        f"/api/establecimientos/{a}/anios", headers=cabecera
    ).status_code == 200

    borrado = cliente_bd.delete(
        f"/api/establecimientos/{a}/usuarios/{usuario}/roles/DOCENTE"
    )
    assert borrado.status_code == 204

    assert cliente_bd.get(
        f"/api/establecimientos/{a}/anios", headers=cabecera
    ).status_code == 403


def test_asignar_dos_veces_el_mismo_rol_es_idempotente(cliente_bd: TestClient) -> None:
    a = _crear_establecimiento(cliente_bd, "Liceo A")
    usuario = crear_usuario_en_bd(
        cliente_bd, nombre="Docente", correo=DOCENTE, clave=CLAVE_DOCENTE
    )

    _asignar(cliente_bd, a, usuario, "DOCENTE")
    _asignar(cliente_bd, a, usuario, "DOCENTE")

    filas = cliente_bd.get(f"/api/establecimientos/{a}/usuarios").json()
    assert [fila["rol"] for fila in filas].count("DOCENTE") == 1


def test_rol_inexistente_devuelve_422(cliente_bd: TestClient) -> None:
    a = _crear_establecimiento(cliente_bd, "Liceo A")
    usuario = crear_usuario_en_bd(
        cliente_bd, nombre="Docente", correo=DOCENTE, clave=CLAVE_DOCENTE
    )

    respuesta = cliente_bd.post(
        f"/api/establecimientos/{a}/usuarios/{usuario}/roles",
        json={"rol": "INVENTADO"},
    )

    assert respuesta.status_code == 422


def test_asignar_rol_a_usuario_inexistente_devuelve_404(cliente_bd: TestClient) -> None:
    a = _crear_establecimiento(cliente_bd, "Liceo A")

    respuesta = cliente_bd.post(
        f"/api/establecimientos/{a}/usuarios/no-existe/roles",
        json={"rol": "DOCENTE"},
    )

    assert respuesta.status_code == 404
