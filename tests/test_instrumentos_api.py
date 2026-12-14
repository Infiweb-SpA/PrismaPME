"""Pruebas de instrumentos versionados (T3.2)."""

from __future__ import annotations

from conftest import cabecera_de, crear_usuario_en_bd, fabrica_de
from fastapi.testclient import TestClient
from sqlalchemy import text

from prismapme.application import pme
from prismapme.infrastructure.db.unit_of_work import UnitOfWork

BASE = "/api/establecimientos"

DEFINICION_CHECKLIST = {
    "criterios": [
        {
            "nombre": "Participa activamente",
            "descripcion": "Interviene en las actividades",
            "puntaje_maximo": 10,
            "niveles": [],
        },
        {
            "nombre": "Cumple las normas",
            "puntaje_maximo": 5,
            "niveles": [],
        },
    ]
}

DEFINICION_RUBRICA = {
    "criterios": [
        {
            "nombre": "Expresión oral",
            "descripcion": "Claridad y fluidez",
            "puntaje_maximo": 3,
            "niveles": [
                {"nombre": "Logrado", "puntaje": 3, "descripcion": "Claro"},
                {"nombre": "En desarrollo", "puntaje": 2},
                {"nombre": "Inicial", "puntaje": 0},
            ],
        }
    ]
}


def _preparar(cliente: TestClient) -> tuple[str, str, str]:
    with UnitOfWork(fabrica_de(cliente)) as uow:
        pme.sembrar_catalogo(uow)
    establecimiento = cliente.post(
        "/api/establecimientos", json={"nombre": "Liceo Instrumentos"}
    ).json()["id"]
    anio = cliente.post(
        f"{BASE}/{establecimiento}/anios", json={"nombre": "2026"}
    ).json()["id"]
    assert cliente.post(f"{BASE}/{establecimiento}/anios/{anio}/activar").status_code == 200
    assert cliente.post(
        f"{BASE}/{establecimiento}/pme/estandares",
        json={"anio_escolar_id": anio, "codigo": "8.2"},
    ).status_code == 201
    accion = cliente.post(
        f"{BASE}/{establecimiento}/pme/acciones",
        json={
            "anio_escolar_id": anio,
            "codigo_estandar": "8.2",
            "nombre": "Taller de convivencia",
            "meta": "Meta",
            "responsable": "UTP",
        },
    ).json()["id"]
    taller = cliente.post(
        f"{BASE}/{establecimiento}/talleres",
        json={
            "anio_escolar_id": anio,
            "accion_pme_id": accion,
            "tipo": "TALLER",
            "nombre": "Taller de teatro",
        },
    ).json()["id"]
    return str(establecimiento), str(anio), str(taller)


def _crear_instrumento(
    cliente: TestClient,
    establecimiento: str,
    taller: str,
    *,
    nombre: str = "Pauta de observación",
    tipo: str = "CHECKLIST",
    headers: dict[str, str] | None = None,
):
    return cliente.post(
        f"{BASE}/{establecimiento}/talleres/{taller}/instrumentos",
        json={"nombre": nombre, "tipo": tipo, "descripcion": "Instrumento de prueba"},
        headers=headers,
    )


def _definir(
    cliente: TestClient,
    establecimiento: str,
    instrumento: str,
    version: str,
    definicion: dict,
    headers: dict[str, str] | None = None,
):
    return cliente.put(
        f"{BASE}/{establecimiento}/instrumentos/{instrumento}/versiones/{version}",
        json=definicion,
        headers=headers,
    )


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


def test_crear_instrumento_nace_en_borrador_y_lista(
    cliente_bd: TestClient,
) -> None:
    establecimiento, _, taller = _preparar(cliente_bd)

    creado = _crear_instrumento(cliente_bd, establecimiento, taller)
    assert creado.status_code == 201, creado.text
    cuerpo = creado.json()
    assert cuerpo["tipo"] == "CHECKLIST"
    assert len(cuerpo["versiones"]) == 1
    assert cuerpo["versiones"][0]["numero"] == 1
    assert cuerpo["versiones"][0]["estado"] == "BORRADOR"

    rubrica = _crear_instrumento(
        cliente_bd,
        establecimiento,
        taller,
        nombre="Rúbrica de exposición",
        tipo="RUBRICA",
    )
    assert rubrica.status_code == 201

    listado = cliente_bd.get(
        f"{BASE}/{establecimiento}/talleres/{taller}/instrumentos"
    )
    assert {fila["tipo"] for fila in listado.json()} == {"CHECKLIST", "RUBRICA"}

    acciones = {
        fila["accion"]
        for fila in cliente_bd.get(
            "/api/auditoria", params={"establecimiento_id": establecimiento}
        ).json()
    }
    assert "instrumento.creado" in acciones


def test_definir_checklist_y_reemplazar(cliente_bd: TestClient) -> None:
    establecimiento, _, taller = _preparar(cliente_bd)
    instrumento = _crear_instrumento(cliente_bd, establecimiento, taller).json()
    version = instrumento["versiones"][0]["id"]

    definido = _definir(
        cliente_bd, establecimiento, instrumento["id"], version, DEFINICION_CHECKLIST
    )
    assert definido.status_code == 200, definido.text
    cuerpo = definido.json()
    assert cuerpo["estado"] == "BORRADOR"
    assert [c["nombre"] for c in cuerpo["criterios"]] == [
        "Participa activamente",
        "Cumple las normas",
    ]
    assert cuerpo["criterios"][0]["orden"] == 1
    assert cuerpo["criterios"][0]["puntaje_maximo"] == 10

    reemplazo = _definir(
        cliente_bd,
        establecimiento,
        instrumento["id"],
        version,
        {
            "criterios": [
                {"nombre": "Criterio único", "puntaje_maximo": 7, "niveles": []}
            ]
        },
    )
    assert reemplazo.status_code == 200
    assert [c["nombre"] for c in reemplazo.json()["criterios"]] == ["Criterio único"]

    detalle = cliente_bd.get(
        f"{BASE}/{establecimiento}/instrumentos/{instrumento['id']}/versiones/{version}"
    )
    assert detalle.status_code == 200
    assert len(detalle.json()["criterios"]) == 1


def test_rubrica_con_niveles_y_validaciones(cliente_bd: TestClient) -> None:
    establecimiento, _, taller = _preparar(cliente_bd)
    rubrica = _crear_instrumento(
        cliente_bd, establecimiento, taller, tipo="RUBRICA"
    ).json()
    version = rubrica["versiones"][0]["id"]

    definida = _definir(
        cliente_bd, establecimiento, rubrica["id"], version, DEFINICION_RUBRICA
    )
    assert definida.status_code == 200, definida.text
    niveles = definida.json()["criterios"][0]["niveles"]
    assert [n["nombre"] for n in niveles] == ["Logrado", "En desarrollo", "Inicial"]
    assert [n["orden"] for n in niveles] == [1, 2, 3]

    vacia = _definir(
        cliente_bd, establecimiento, rubrica["id"], version, {"criterios": []}
    )
    un_nivel = _definir(
        cliente_bd,
        establecimiento,
        rubrica["id"],
        version,
        {
            "criterios": [
                {
                    "nombre": "Criterio",
                    "puntaje_maximo": 3,
                    "niveles": [{"nombre": "Único", "puntaje": 3}],
                }
            ]
        },
    )
    puntaje_excedido = _definir(
        cliente_bd,
        establecimiento,
        rubrica["id"],
        version,
        {
            "criterios": [
                {
                    "nombre": "Criterio",
                    "puntaje_maximo": 3,
                    "niveles": [
                        {"nombre": "Alto", "puntaje": 4},
                        {"nombre": "Bajo", "puntaje": 0},
                    ],
                }
            ]
        },
    )
    repetido = _definir(
        cliente_bd,
        establecimiento,
        rubrica["id"],
        version,
        {
            "criterios": [
                {"nombre": "Igual", "puntaje_maximo": 3, "niveles": []},
                {"nombre": "igual", "puntaje_maximo": 3, "niveles": []},
            ]
        },
    )

    assert vacia.status_code == 422
    assert "al menos un criterio" in vacia.json()["detail"]
    assert un_nivel.status_code == 422
    assert "al menos 2 niveles" in un_nivel.json()["detail"]
    assert puntaje_excedido.status_code == 422
    assert repetido.status_code == 422


def test_una_version_fuera_de_borrador_es_inmutable(cliente_bd: TestClient) -> None:
    establecimiento, _, taller = _preparar(cliente_bd)
    instrumento = _crear_instrumento(cliente_bd, establecimiento, taller).json()
    version = instrumento["versiones"][0]["id"]
    assert _definir(
        cliente_bd, establecimiento, instrumento["id"], version, DEFINICION_CHECKLIST
    ).status_code == 200

    with UnitOfWork(fabrica_de(cliente_bd)) as uow:
        uow.requiere_sesion().execute(
            text("update instrumento_version set estado = 'EN_REVISION' where id = :id"),
            {"id": version},
        )

    intento = _definir(
        cliente_bd,
        establecimiento,
        instrumento["id"],
        version,
        {"criterios": [{"nombre": "Otro", "puntaje_maximo": 1, "niveles": []}]},
    )

    assert intento.status_code == 409
    assert "BORRADOR" in intento.json()["detail"]
    # La lectura sigue funcionando.
    assert (
        cliente_bd.get(
            f"{BASE}/{establecimiento}/instrumentos/{instrumento['id']}/versiones/{version}"
        ).status_code
        == 200
    )


def test_nueva_version_copia_y_es_editable_sin_tocar_la_anterior(
    cliente_bd: TestClient,
) -> None:
    establecimiento, _, taller = _preparar(cliente_bd)
    instrumento = _crear_instrumento(
        cliente_bd, establecimiento, taller, tipo="RUBRICA"
    ).json()
    v1 = instrumento["versiones"][0]["id"]
    assert _definir(
        cliente_bd, establecimiento, instrumento["id"], v1, DEFINICION_RUBRICA
    ).status_code == 200

    nueva = cliente_bd.post(
        f"{BASE}/{establecimiento}/instrumentos/{instrumento['id']}/versiones"
    )
    assert nueva.status_code == 201, nueva.text
    cuerpo = nueva.json()
    assert cuerpo["numero"] == 2
    assert cuerpo["estado"] == "BORRADOR"
    assert cuerpo["criterios"][0]["nombre"] == "Expresión oral"
    assert len(cuerpo["criterios"][0]["niveles"]) == 3

    cambio = _definir(
        cliente_bd,
        establecimiento,
        instrumento["id"],
        cuerpo["id"],
        {
            "criterios": [
                {
                    "nombre": "Expresión oral",
                    "puntaje_maximo": 4,
                    "niveles": [
                        {"nombre": "Logrado", "puntaje": 4},
                        {"nombre": "Inicial", "puntaje": 0},
                    ],
                }
            ]
        },
    )
    assert cambio.status_code == 200

    detalle_v1 = cliente_bd.get(
        f"{BASE}/{establecimiento}/instrumentos/{instrumento['id']}/versiones/{v1}"
    ).json()
    assert detalle_v1["criterios"][0]["puntaje_maximo"] == 3
    assert len(detalle_v1["criterios"][0]["niveles"]) == 3


def test_actualizar_y_eliminar_instrumento(cliente_bd: TestClient) -> None:
    establecimiento, _, taller = _preparar(cliente_bd)
    instrumento = _crear_instrumento(cliente_bd, establecimiento, taller).json()

    actualizado = cliente_bd.patch(
        f"{BASE}/{establecimiento}/instrumentos/{instrumento['id']}",
        json={"nombre": "Pauta oficial", "descripcion": "Versión de prueba"},
    )
    assert actualizado.status_code == 200
    assert actualizado.json()["nombre"] == "Pauta oficial"

    assert (
        cliente_bd.delete(
            f"{BASE}/{establecimiento}/instrumentos/{instrumento['id']}"
        ).status_code
        == 204
    )
    assert (
        cliente_bd.get(
            f"{BASE}/{establecimiento}/talleres/{taller}/instrumentos"
        ).json()
        == []
    )

    otro = _crear_instrumento(cliente_bd, establecimiento, taller).json()
    with UnitOfWork(fabrica_de(cliente_bd)) as uow:
        uow.requiere_sesion().execute(
            text("update instrumento_version set estado = 'VALIDADO' where instrumento_id = :id"),
            {"id": otro["id"]},
        )
    bloqueado = cliente_bd.delete(
        f"{BASE}/{establecimiento}/instrumentos/{otro['id']}"
    )
    assert bloqueado.status_code == 409


def test_un_anio_cerrado_bloquea_los_instrumentos(cliente_bd: TestClient) -> None:
    establecimiento, anio, taller = _preparar(cliente_bd)
    instrumento = _crear_instrumento(cliente_bd, establecimiento, taller).json()
    version = instrumento["versiones"][0]["id"]
    assert cliente_bd.post(f"{BASE}/{establecimiento}/anios/{anio}/cerrar").status_code == 200

    assert _crear_instrumento(cliente_bd, establecimiento, taller).status_code == 409
    assert (
        _definir(
            cliente_bd,
            establecimiento,
            instrumento["id"],
            version,
            DEFINICION_CHECKLIST,
        ).status_code
        == 409
    )
    assert (
        cliente_bd.post(
            f"{BASE}/{establecimiento}/instrumentos/{instrumento['id']}/versiones"
        ).status_code
        == 409
    )
    assert (
        cliente_bd.delete(
            f"{BASE}/{establecimiento}/instrumentos/{instrumento['id']}"
        ).status_code
        == 409
    )
    assert (
        cliente_bd.get(
            f"{BASE}/{establecimiento}/instrumentos/{instrumento['id']}/versiones/{version}"
        ).status_code
        == 200
    )


def test_instrumentos_no_cruzan_establecimientos(cliente_bd: TestClient) -> None:
    a, _, taller_a = _preparar(cliente_bd)
    b, _, taller_b = _preparar(cliente_bd)
    instrumento = _crear_instrumento(cliente_bd, a, taller_a).json()
    version = instrumento["versiones"][0]["id"]

    assert (
        cliente_bd.get(
            f"{BASE}/{b}/instrumentos/{instrumento['id']}/versiones/{version}"
        ).status_code
        == 404
    )
    assert (
        cliente_bd.patch(
            f"{BASE}/{b}/instrumentos/{instrumento['id']}", json={"nombre": "Ajeno"}
        ).status_code
        == 404
    )
    assert (
        cliente_bd.post(
            f"{BASE}/{b}/instrumentos/{instrumento['id']}/versiones"
        ).status_code
        == 404
    )
    # Un taller de otro establecimiento tampoco acepta instrumentos.
    assert _crear_instrumento(cliente_bd, b, taller_a).status_code == 404
    assert _crear_instrumento(cliente_bd, b, taller_b).status_code == 201


def test_permisos_de_instrumentos(cliente_bd: TestClient) -> None:
    establecimiento, _, taller = _preparar(cliente_bd)
    docente = _usuario_con_rol(
        cliente_bd, establecimiento, "docente.inst@liceo.cl", "DOCENTE"
    )
    utp = _usuario_con_rol(
        cliente_bd, establecimiento, "utp.inst@liceo.cl", "UTP"
    )

    creado = _crear_instrumento(
        cliente_bd, establecimiento, taller, headers=docente
    )
    assert creado.status_code == 201, creado.text
    version = creado.json()["versiones"][0]["id"]

    assert _definir(
        cliente_bd,
        establecimiento,
        creado.json()["id"],
        version,
        DEFINICION_CHECKLIST,
        headers=docente,
    ).status_code == 200

    # UTP lee pero no edita instrumentos.
    assert cliente_bd.get(
        f"{BASE}/{establecimiento}/instrumentos/{creado.json()['id']}/versiones/{version}",
        headers=utp,
    ).status_code == 200
    assert _definir(
        cliente_bd,
        establecimiento,
        creado.json()["id"],
        version,
        DEFINICION_CHECKLIST,
        headers=utp,
    ).status_code == 403
    assert _crear_instrumento(
        cliente_bd, establecimiento, taller, headers=utp
    ).status_code == 403
