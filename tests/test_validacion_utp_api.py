"""Pruebas del flujo de validación UTP de instrumentos (T3.3)."""

from __future__ import annotations

from conftest import cabecera_de, crear_usuario_en_bd, fabrica_de
from fastapi.testclient import TestClient

from prismapme.application import pme
from prismapme.infrastructure.db.unit_of_work import UnitOfWork

BASE = "/api/establecimientos"
DEFINICION = {
    "criterios": [
        {"nombre": "Participa", "puntaje_maximo": 10, "niveles": []}
    ]
}


def _preparar(
    cliente: TestClient,
) -> tuple[str, str, str, str]:
    """Devuelve (establecimiento, instrumento, version, anio)."""
    with UnitOfWork(fabrica_de(cliente)) as uow:
        pme.sembrar_catalogo(uow)
    establecimiento = cliente.post(
        "/api/establecimientos", json={"nombre": "Liceo UTP"}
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
    instrumento = cliente.post(
        f"{BASE}/{establecimiento}/talleres/{taller}/instrumentos",
        json={"nombre": "Pauta de observación", "tipo": "CHECKLIST"},
    ).json()
    version = instrumento["versiones"][0]["id"]
    assert cliente.put(
        f"{BASE}/{establecimiento}/instrumentos/{instrumento['id']}/versiones/{version}",
        json=DEFINICION,
    ).status_code == 200
    return str(establecimiento), str(instrumento["id"]), str(version), str(anio)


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


def _enviar(
    cliente: TestClient,
    establecimiento: str,
    instrumento: str,
    version: str,
    headers: dict[str, str] | None = None,
):
    return cliente.post(
        f"{BASE}/{establecimiento}/instrumentos/{instrumento}/versiones/{version}/enviar-revision",
        headers=headers,
    )


def _revisar(
    cliente: TestClient,
    establecimiento: str,
    instrumento: str,
    version: str,
    resultado: str,
    observaciones: str | None = None,
    headers: dict[str, str] | None = None,
):
    cuerpo: dict[str, object] = {"resultado": resultado}
    if observaciones is not None:
        cuerpo["observaciones"] = observaciones
    return cliente.post(
        f"{BASE}/{establecimiento}/instrumentos/{instrumento}/versiones/{version}/revisar",
        json=cuerpo,
        headers=headers,
    )


def test_flujo_completo_envio_y_validacion(cliente_bd: TestClient) -> None:
    establecimiento, instrumento, version, _ = _preparar(cliente_bd)
    docente = _usuario_con_rol(
        cliente_bd, establecimiento, "docente.utp@liceo.cl", "DOCENTE"
    )
    utp = _usuario_con_rol(cliente_bd, establecimiento, "utp.val@liceo.cl", "UTP")

    envio = _enviar(cliente_bd, establecimiento, instrumento, version, headers=docente)
    assert envio.status_code == 200, envio.text
    cuerpo = envio.json()
    assert cuerpo["estado"] == "EN_REVISION"
    assert cuerpo["enviada_en"] is not None
    assert cuerpo["enviada_por_nombre"] == "Docente"

    revision = _revisar(
        cliente_bd, establecimiento, instrumento, version, "VALIDADO", headers=utp
    )
    assert revision.status_code == 200, revision.text
    validada = revision.json()
    assert validada["estado"] == "VALIDADO"
    assert validada["revisada_en"] is not None
    assert validada["revisada_por_nombre"] == "Utp"
    assert validada["observaciones"] is None

    detalle = cliente_bd.get(
        f"{BASE}/{establecimiento}/instrumentos/{instrumento}/versiones/{version}"
    ).json()
    assert detalle["estado"] == "VALIDADO"

    acciones = {
        fila["accion"]
        for fila in cliente_bd.get(
            "/api/auditoria", params={"establecimiento_id": establecimiento}
        ).json()
    }
    assert {
        "instrumento.version.enviada_revision",
        "instrumento.version.revisada",
    } <= acciones


def test_observar_exige_observaciones_y_deja_la_version_inmutable(
    cliente_bd: TestClient,
) -> None:
    establecimiento, instrumento, version, _ = _preparar(cliente_bd)
    utp = _usuario_con_rol(cliente_bd, establecimiento, "utp.obs@liceo.cl", "UTP")
    assert _enviar(cliente_bd, establecimiento, instrumento, version).status_code == 200

    sin_observaciones = _revisar(
        cliente_bd, establecimiento, instrumento, version, "OBSERVADO", headers=utp
    )
    assert sin_observaciones.status_code == 422
    assert "observaciones" in sin_observaciones.json()["detail"]

    observada = _revisar(
        cliente_bd,
        establecimiento,
        instrumento,
        version,
        "OBSERVADO",
        observaciones="Falta describir el nivel inicial.",
        headers=utp,
    )
    assert observada.status_code == 200, observada.text
    cuerpo = observada.json()
    assert cuerpo["estado"] == "OBSERVADO"
    assert "nivel inicial" in cuerpo["observaciones"]

    assert (
        cliente_bd.put(
            f"{BASE}/{establecimiento}/instrumentos/{instrumento}/versiones/{version}",
            json=DEFINICION,
        ).status_code
        == 409
    )
    # Una versión observada ya no se revisa de nuevo: se crea una nueva versión.
    assert (
        _revisar(
            cliente_bd, establecimiento, instrumento, version, "VALIDADO", headers=utp
        ).status_code
        == 409
    )
    nueva = cliente_bd.post(
        f"{BASE}/{establecimiento}/instrumentos/{instrumento}/versiones"
    )
    assert nueva.status_code == 201
    assert nueva.json()["estado"] == "BORRADOR"
    assert nueva.json()["numero"] == 2


def test_transiciones_invalidas(cliente_bd: TestClient) -> None:
    establecimiento, instrumento, version, _ = _preparar(cliente_bd)
    utp = _usuario_con_rol(cliente_bd, establecimiento, "utp.trans@liceo.cl", "UTP")

    # Desde BORRADOR no se puede validar directamente.
    directo = _revisar(
        cliente_bd, establecimiento, instrumento, version, "VALIDADO", headers=utp
    )
    assert directo.status_code == 409
    assert "BORRADOR" in directo.json()["detail"]

    assert _enviar(cliente_bd, establecimiento, instrumento, version).status_code == 200

    # En revisión no se envía de nuevo.
    reenvio = _enviar(cliente_bd, establecimiento, instrumento, version)
    assert reenvio.status_code == 409
    assert "EN_REVISION" in reenvio.json()["detail"]

    assert (
        _revisar(cliente_bd, establecimiento, instrumento, version, "VALIDADO", headers=utp)
        .status_code
        == 200
    )
    # Una versión validada es terminal.
    assert (
        _enviar(cliente_bd, establecimiento, instrumento, version).status_code == 409
    )
    assert (
        _revisar(cliente_bd, establecimiento, instrumento, version, "OBSERVADO", "x", headers=utp)
        .status_code
        == 409
    )


def test_no_se_envia_sin_criterios(cliente_bd: TestClient) -> None:
    establecimiento, _, _, anio = _preparar(cliente_bd)
    # Instrumento vacío en el mismo taller.
    taller = cliente_bd.get(
        f"{BASE}/{establecimiento}/talleres", params={"anio_escolar_id": anio}
    ).json()[0]["id"]
    vacio = cliente_bd.post(
        f"{BASE}/{establecimiento}/talleres/{taller}/instrumentos",
        json={"nombre": "Sin criterios", "tipo": "CHECKLIST"},
    ).json()

    envio = _enviar(
        cliente_bd,
        establecimiento,
        vacio["id"],
        vacio["versiones"][0]["id"],
    )

    assert envio.status_code == 409
    assert "criterios" in envio.json()["detail"]


def test_permisos_de_envio_y_revision(cliente_bd: TestClient) -> None:
    establecimiento, instrumento, version, _ = _preparar(cliente_bd)
    docente = _usuario_con_rol(
        cliente_bd, establecimiento, "docente.perm@liceo.cl", "DOCENTE"
    )
    utp = _usuario_con_rol(cliente_bd, establecimiento, "utp.perm@liceo.cl", "UTP")
    direccion = _usuario_con_rol(
        cliente_bd, establecimiento, "director.perm@liceo.cl", "DIRECTOR"
    )

    # UTP no envía a revisión (no tiene talleres.editar).
    assert (
        _enviar(cliente_bd, establecimiento, instrumento, version, headers=utp).status_code
        == 403
    )
    assert (
        _enviar(
            cliente_bd, establecimiento, instrumento, version, headers=docente
        ).status_code
        == 200
    )
    # Docente y dirección no validan (no tienen talleres.validar).
    assert (
        _revisar(
            cliente_bd, establecimiento, instrumento, version, "VALIDADO", headers=docente
        ).status_code
        == 403
    )
    assert (
        _revisar(
            cliente_bd, establecimiento, instrumento, version, "VALIDADO", headers=direccion
        ).status_code
        == 403
    )
    assert (
        _revisar(
            cliente_bd, establecimiento, instrumento, version, "VALIDADO", headers=utp
        ).status_code
        == 200
    )


def test_anio_cerrado_bloquea_envio_y_revision(cliente_bd: TestClient) -> None:
    establecimiento, instrumento, version, anio = _preparar(cliente_bd)
    utp = _usuario_con_rol(cliente_bd, establecimiento, "utp.cerr@liceo.cl", "UTP")
    # Segundo instrumento que queda en BORRADOR.
    taller = cliente_bd.get(
        f"{BASE}/{establecimiento}/talleres", params={"anio_escolar_id": anio}
    ).json()[0]["id"]
    segundo = cliente_bd.post(
        f"{BASE}/{establecimiento}/talleres/{taller}/instrumentos",
        json={"nombre": "Otro instrumento", "tipo": "CHECKLIST"},
    ).json()
    version_segunda = segundo["versiones"][0]["id"]
    assert (
        cliente_bd.put(
            f"{BASE}/{establecimiento}/instrumentos/{segundo['id']}/versiones/{version_segunda}",
            json=DEFINICION,
        ).status_code
        == 200
    )
    assert _enviar(cliente_bd, establecimiento, instrumento, version).status_code == 200
    assert cliente_bd.post(f"{BASE}/{establecimiento}/anios/{anio}/cerrar").status_code == 200

    assert (
        _revisar(
            cliente_bd, establecimiento, instrumento, version, "VALIDADO", headers=utp
        ).status_code
        == 409
    )
    assert (
        _enviar(cliente_bd, establecimiento, segundo["id"], version_segunda).status_code
        == 409
    )


def test_validacion_aislada_por_establecimiento(cliente_bd: TestClient) -> None:
    a, instrumento, version, _ = _preparar(cliente_bd)
    b = cliente_bd.post("/api/establecimientos", json={"nombre": "Liceo B"}).json()["id"]

    assert _enviar(cliente_bd, b, instrumento, version).status_code == 404
    assert (
        _revisar(cliente_bd, b, instrumento, version, "VALIDADO").status_code == 404
    )
    assert a != b
