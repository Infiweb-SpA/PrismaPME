"""Pruebas de la selección anual de estándares PME (T2.2)."""

from __future__ import annotations

from conftest import cabecera_de, crear_usuario_en_bd, fabrica_de
from fastapi.testclient import TestClient

from prismapme.application import pme
from prismapme.infrastructure.db.unit_of_work import UnitOfWork

BASE = "/api/establecimientos"


def _preparar(cliente: TestClient, nombre: str = "Liceo PME") -> tuple[str, str]:
    with UnitOfWork(fabrica_de(cliente)) as uow:
        pme.sembrar_catalogo(uow)
    establecimiento = cliente.post(
        "/api/establecimientos", json={"nombre": nombre}
    ).json()["id"]
    anio = cliente.post(
        f"{BASE}/{establecimiento}/anios", json={"nombre": "2026"}
    ).json()["id"]
    assert cliente.post(f"{BASE}/{establecimiento}/anios/{anio}/activar").status_code == 200
    return str(establecimiento), str(anio)


def _seleccionar(
    cliente: TestClient,
    establecimiento: str,
    anio: str,
    codigo: str,
    headers: dict[str, str] | None = None,
):
    return cliente.post(
        f"{BASE}/{establecimiento}/pme/estandares",
        json={"anio_escolar_id": anio, "codigo": codigo},
        headers=headers,
    )


def _seleccion(
    cliente: TestClient, establecimiento: str, anio: str, headers: dict[str, str] | None = None
) -> dict:
    respuesta = cliente.get(
        f"{BASE}/{establecimiento}/pme",
        params={"anio_escolar_id": anio},
        headers=headers,
    )
    assert respuesta.status_code == 200, respuesta.text
    return respuesta.json()


def _usuario_con_rol(
    cliente: TestClient, establecimiento: str, correo: str, rol: str
) -> dict[str, str]:
    usuario = crear_usuario_en_bd(
        cliente, nombre=rol.title(), correo=correo, clave="clave12345"
    )
    assert (
        cliente.post(
            f"{BASE}/{establecimiento}/usuarios/{usuario}/roles", json={"rol": rol}
        ).status_code
        == 204
    )
    return cabecera_de(cliente, correo, "clave12345")


def test_seleccionar_listar_y_auditar(cliente_bd: TestClient) -> None:
    establecimiento, anio = _preparar(cliente_bd)

    vacia = _seleccion(cliente_bd, establecimiento, anio)
    assert vacia["total"] == 0
    assert vacia["pme_anual_id"] is None

    primera = _seleccionar(cliente_bd, establecimiento, anio, "8.2")
    assert primera.status_code == 201, primera.text
    assert primera.json()["codigo"] == "8.2"
    assert primera.json()["subdimension"] == "Convivencia"
    assert primera.json()["dimension"] == "Formación y convivencia"
    assert primera.json()["fuente_pagina"] == 85

    assert _seleccionar(cliente_bd, establecimiento, anio, "1.1").status_code == 201

    llena = _seleccion(cliente_bd, establecimiento, anio)
    assert llena["pme_anual_id"] is not None
    assert llena["total"] == 2
    assert [e["codigo"] for e in llena["estandares"]] == ["1.1", "8.2"]

    acciones = {
        fila["accion"]
        for fila in cliente_bd.get(
            "/api/auditoria", params={"establecimiento_id": establecimiento}
        ).json()
    }
    assert "pme.estandar.seleccionado" in acciones


def test_no_se_repite_y_codigo_inexistente_es_404(cliente_bd: TestClient) -> None:
    establecimiento, anio = _preparar(cliente_bd)
    assert _seleccionar(cliente_bd, establecimiento, anio, "3.1").status_code == 201

    repetido = _seleccionar(cliente_bd, establecimiento, anio, "3.1")
    inexistente = _seleccionar(cliente_bd, establecimiento, anio, "99.9")

    assert repetido.status_code == 409
    assert "ya está seleccionado" in repetido.json()["detail"]
    assert inexistente.status_code == 404


def test_el_anio_debe_ser_del_establecimiento(cliente_bd: TestClient) -> None:
    _, anio = _preparar(cliente_bd, "Liceo A")
    otro, _ = _preparar(cliente_bd, "Liceo B")

    listado = cliente_bd.get(
        f"{BASE}/{otro}/pme", params={"anio_escolar_id": anio}
    )
    seleccion = _seleccionar(cliente_bd, otro, anio, "1.1")

    assert listado.status_code == 404
    assert seleccion.status_code == 404


def test_un_anio_cerrado_bloquea_la_seleccion(cliente_bd: TestClient) -> None:
    establecimiento, anio = _preparar(cliente_bd)
    assert _seleccionar(cliente_bd, establecimiento, anio, "2.1").status_code == 201
    assert cliente_bd.post(f"{BASE}/{establecimiento}/anios/{anio}/cerrar").status_code == 200

    assert _seleccionar(cliente_bd, establecimiento, anio, "2.2").status_code == 409
    assert (
        cliente_bd.delete(
            f"{BASE}/{establecimiento}/pme/estandares/2.1",
            params={"anio_escolar_id": anio},
        ).status_code
        == 409
    )
    # La lectura sigue disponible en un año cerrado.
    assert _seleccion(cliente_bd, establecimiento, anio)["total"] == 1


def test_retirar_estandar(cliente_bd: TestClient) -> None:
    establecimiento, anio = _preparar(cliente_bd)
    assert _seleccionar(cliente_bd, establecimiento, anio, "8.2").status_code == 201

    retiro = cliente_bd.delete(
        f"{BASE}/{establecimiento}/pme/estandares/8.2",
        params={"anio_escolar_id": anio},
    )
    assert retiro.status_code == 204
    assert _seleccion(cliente_bd, establecimiento, anio)["total"] == 0

    segundo = cliente_bd.delete(
        f"{BASE}/{establecimiento}/pme/estandares/8.2",
        params={"anio_escolar_id": anio},
    )
    assert segundo.status_code == 404


def test_la_seleccion_no_se_filtra_entre_establecimientos(
    cliente_bd: TestClient,
) -> None:
    a, anio_a = _preparar(cliente_bd, "Liceo A")
    b, anio_b = _preparar(cliente_bd, "Liceo B")
    assert _seleccionar(cliente_bd, a, anio_a, "1.1").status_code == 201

    assert _seleccion(cliente_bd, a, anio_a)["total"] == 1
    assert _seleccion(cliente_bd, b, anio_b)["total"] == 0


def test_permisos_de_seleccion(cliente_bd: TestClient) -> None:
    establecimiento, anio = _preparar(cliente_bd)
    docente = _usuario_con_rol(
        cliente_bd, establecimiento, "docente.pme@liceo.cl", "DOCENTE"
    )
    utp = _usuario_con_rol(cliente_bd, establecimiento, "utp.pme@liceo.cl", "UTP")

    assert cliente_bd.get(
        f"{BASE}/{establecimiento}/pme",
        params={"anio_escolar_id": anio},
        headers=docente,
    ).status_code == 403
    assert (
        _seleccionar(cliente_bd, establecimiento, anio, "1.1", headers=docente).status_code
        == 403
    )

    assert _seleccion(cliente_bd, establecimiento, anio, headers=utp)["total"] == 0
    assert (
        _seleccionar(cliente_bd, establecimiento, anio, "1.1", headers=utp).status_code
        == 201
    )
