"""Pruebas de talleres y salidas pedagógicas (T3.1)."""

from __future__ import annotations

from conftest import cabecera_de, crear_usuario_en_bd, fabrica_de
from fastapi.testclient import TestClient

from prismapme.application import pme
from prismapme.infrastructure.db.unit_of_work import UnitOfWork

BASE = "/api/establecimientos"


def _preparar(
    cliente: TestClient, nombre: str = "Liceo Talleres"
) -> tuple[str, str, str, str]:
    with UnitOfWork(fabrica_de(cliente)) as uow:
        pme.sembrar_catalogo(uow)
    establecimiento = cliente.post(
        "/api/establecimientos", json={"nombre": nombre}
    ).json()["id"]
    anio = cliente.post(
        f"{BASE}/{establecimiento}/anios", json={"nombre": "2026"}
    ).json()["id"]
    assert cliente.post(f"{BASE}/{establecimiento}/anios/{anio}/activar").status_code == 200
    for codigo in ("8.2", "1.1"):
        assert cliente.post(
            f"{BASE}/{establecimiento}/pme/estandares",
            json={"anio_escolar_id": anio, "codigo": codigo},
        ).status_code == 201
    acciones = []
    for codigo, nombre_accion in (("8.2", "Taller de convivencia"), ("1.1", "Revisión PEI")):
        respuesta = cliente.post(
            f"{BASE}/{establecimiento}/pme/acciones",
            json={
                "anio_escolar_id": anio,
                "codigo_estandar": codigo,
                "nombre": nombre_accion,
                "meta": "Meta de la acción",
                "responsable": "Equipo directivo",
            },
        )
        assert respuesta.status_code == 201, respuesta.text
        acciones.append(respuesta.json()["id"])
    return str(establecimiento), str(anio), acciones[0], acciones[1]


def _crear(
    cliente: TestClient,
    establecimiento: str,
    anio: str,
    accion: str,
    *,
    tipo: str = "TALLER",
    nombre: str = "Taller de teatro",
    headers: dict[str, str] | None = None,
    **cambios: object,
):
    datos = {
        "anio_escolar_id": anio,
        "accion_pme_id": accion,
        "tipo": tipo,
        "nombre": nombre,
        "descripcion": "Encuentros semanales",
        "fecha_inicio": "2026-04-01",
        "fecha_fin": "2026-06-30",
        "lugar": "Sala de artes",
        "responsable": "Profesora de artes",
        **cambios,
    }
    return cliente.post(
        f"{BASE}/{establecimiento}/talleres", json=datos, headers=headers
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


def test_crear_listar_y_auditar_talleres(cliente_bd: TestClient) -> None:
    establecimiento, anio, accion, _ = _preparar(cliente_bd)

    taller = _crear(cliente_bd, establecimiento, anio, accion)
    salida = _crear(
        cliente_bd,
        establecimiento,
        anio,
        accion,
        tipo="SALIDA",
        nombre="Salida al museo",
        lugar="Museo Nacional",
    )

    assert taller.status_code == 201, taller.text
    assert salida.status_code == 201, salida.text
    cuerpo = taller.json()
    assert cuerpo["codigo_estandar"] == "8.2"
    assert cuerpo["tipo"] == "TALLER"
    assert cuerpo["lugar"] == "Sala de artes"

    listado = cliente_bd.get(
        f"{BASE}/{establecimiento}/talleres", params={"anio_escolar_id": anio}
    )
    assert len(listado.json()) == 2

    salidas = cliente_bd.get(
        f"{BASE}/{establecimiento}/talleres",
        params={"anio_escolar_id": anio, "tipo": "SALIDA"},
    )
    assert [fila["nombre"] for fila in salidas.json()] == ["Salida al museo"]

    por_accion = cliente_bd.get(
        f"{BASE}/{establecimiento}/talleres",
        params={"anio_escolar_id": anio, "accion_pme_id": accion},
    )
    assert len(por_accion.json()) == 2

    acciones = {
        fila["accion"]
        for fila in cliente_bd.get(
            "/api/auditoria", params={"establecimiento_id": establecimiento}
        ).json()
    }
    assert "taller.creado" in acciones


def test_validaciones_del_taller(cliente_bd: TestClient) -> None:
    establecimiento, anio, accion, _ = _preparar(cliente_bd)

    fechas = _crear(
        cliente_bd,
        establecimiento,
        anio,
        accion,
        fecha_inicio="2026-06-01",
        fecha_fin="2026-04-01",
    )
    nombre = _crear(cliente_bd, establecimiento, anio, accion, nombre="x")
    tipo = _crear(cliente_bd, establecimiento, anio, accion, tipo="OTRO")

    assert fechas.status_code == 422
    assert "anterior" in fechas.json()["detail"]
    assert nombre.status_code == 422
    assert tipo.status_code == 422


def test_la_accion_debe_ser_del_mismo_anio_y_establecimiento(
    cliente_bd: TestClient,
) -> None:
    establecimiento, anio, accion, _ = _preparar(cliente_bd, "Liceo A")
    otro, _, accion_b, _ = _preparar(cliente_bd, "Liceo B")
    otro_anio = cliente_bd.post(
        f"{BASE}/{establecimiento}/anios", json={"nombre": "2027"}
    ).json()["id"]

    accion_ajena = _crear(cliente_bd, establecimiento, anio, accion_b)
    anio_equivocado = cliente_bd.post(
        f"{BASE}/{establecimiento}/talleres",
        json={
            "anio_escolar_id": otro_anio,
            "accion_pme_id": accion,
            "tipo": "TALLER",
            "nombre": "Taller fuera de año",
        },
    )
    accion_inexistente = _crear(cliente_bd, establecimiento, anio, "no-existe")

    assert accion_ajena.status_code == 404
    assert anio_equivocado.status_code == 404
    assert accion_inexistente.status_code == 404


def test_actualizar_y_eliminar_taller(cliente_bd: TestClient) -> None:
    establecimiento, anio, accion, otra_accion = _preparar(cliente_bd)
    creado = _crear(cliente_bd, establecimiento, anio, accion).json()

    actualizado = cliente_bd.patch(
        f"{BASE}/{establecimiento}/talleres/{creado['id']}",
        json={
            "nombre": "Taller de teatro 2026",
            "tipo": "SALIDA",
            "accion_pme_id": otra_accion,
            "lugar": "Auditorio",
        },
    )
    assert actualizado.status_code == 200, actualizado.text
    cuerpo = actualizado.json()
    assert cuerpo["nombre"] == "Taller de teatro 2026"
    assert cuerpo["tipo"] == "SALIDA"
    assert cuerpo["accion_pme_id"] == otra_accion
    assert cuerpo["codigo_estandar"] == "1.1"

    mal_fecha = cliente_bd.patch(
        f"{BASE}/{establecimiento}/talleres/{creado['id']}",
        json={"fecha_fin": "2025-01-01"},
    )
    assert mal_fecha.status_code == 422

    assert (
        cliente_bd.delete(
            f"{BASE}/{establecimiento}/talleres/{creado['id']}"
        ).status_code
        == 204
    )
    assert (
        cliente_bd.get(
            f"{BASE}/{establecimiento}/talleres", params={"anio_escolar_id": anio}
        ).json()
        == []
    )
    assert (
        cliente_bd.delete(
            f"{BASE}/{establecimiento}/talleres/{creado['id']}"
        ).status_code
        == 404
    )


def test_un_anio_cerrado_bloquea_los_talleres(cliente_bd: TestClient) -> None:
    establecimiento, anio, accion, _ = _preparar(cliente_bd)
    creado = _crear(cliente_bd, establecimiento, anio, accion).json()
    assert cliente_bd.post(f"{BASE}/{establecimiento}/anios/{anio}/cerrar").status_code == 200

    assert _crear(cliente_bd, establecimiento, anio, accion).status_code == 409
    assert (
        cliente_bd.patch(
            f"{BASE}/{establecimiento}/talleres/{creado['id']}",
            json={"nombre": "Otro nombre"},
        ).status_code
        == 409
    )
    assert (
        cliente_bd.delete(
            f"{BASE}/{establecimiento}/talleres/{creado['id']}"
        ).status_code
        == 409
    )
    assert len(
        cliente_bd.get(
            f"{BASE}/{establecimiento}/talleres", params={"anio_escolar_id": anio}
        ).json()
    ) == 1


def test_talleres_no_cruzan_establecimientos(cliente_bd: TestClient) -> None:
    a, anio_a, accion_a, _ = _preparar(cliente_bd, "Liceo A")
    b, anio_b, _, _ = _preparar(cliente_bd, "Liceo B")
    creado = _crear(cliente_bd, a, anio_a, accion_a).json()

    assert (
        cliente_bd.get(
            f"{BASE}/{b}/talleres", params={"anio_escolar_id": anio_b}
        ).json()
        == []
    )
    assert (
        cliente_bd.patch(
            f"{BASE}/{b}/talleres/{creado['id']}", json={"nombre": "Ajeno"}
        ).status_code
        == 404
    )
    assert (
        cliente_bd.delete(f"{BASE}/{b}/talleres/{creado['id']}").status_code == 404
    )


def test_permisos_de_talleres(cliente_bd: TestClient) -> None:
    establecimiento, anio, accion, _ = _preparar(cliente_bd)
    docente = _usuario_con_rol(
        cliente_bd, establecimiento, "docente.talleres@liceo.cl", "DOCENTE"
    )
    utp = _usuario_con_rol(
        cliente_bd, establecimiento, "utp.talleres@liceo.cl", "UTP"
    )
    psicosocial = _usuario_con_rol(
        cliente_bd, establecimiento, "psico.talleres@liceo.cl", "PSICOSOCIAL"
    )

    creado = _crear(
        cliente_bd, establecimiento, anio, accion, headers=docente
    )
    assert creado.status_code == 201, creado.text

    # UTP lee pero no edita; DIRECTOR tampoco; PSICOSOCIAL no tiene talleres.leer.
    assert cliente_bd.get(
        f"{BASE}/{establecimiento}/talleres",
        params={"anio_escolar_id": anio},
        headers=utp,
    ).status_code == 200
    assert _crear(
        cliente_bd, establecimiento, anio, accion, headers=utp
    ).status_code == 403
    assert cliente_bd.get(
        f"{BASE}/{establecimiento}/talleres",
        params={"anio_escolar_id": anio},
        headers=psicosocial,
    ).status_code == 403
