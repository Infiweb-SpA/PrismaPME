"""Pruebas de acciones PME (T2.3)."""

from __future__ import annotations

from conftest import cabecera_de, crear_usuario_en_bd, fabrica_de
from fastapi.testclient import TestClient

from prismapme.application import pme
from prismapme.infrastructure.db.unit_of_work import UnitOfWork

BASE = "/api/establecimientos"


def _preparar(
    cliente: TestClient, nombre: str = "Liceo Acciones"
) -> tuple[str, str]:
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
    return str(establecimiento), str(anio)


def _crear(
    cliente: TestClient,
    establecimiento: str,
    anio: str,
    codigo: str = "8.2",
    *,
    headers: dict[str, str] | None = None,
    **cambios: object,
) -> dict:
    datos = {
        "anio_escolar_id": anio,
        "codigo_estandar": codigo,
        "nombre": "Taller de convivencia positiva",
        "descripcion": "Jornadas con estudiantes",
        "meta": "Reducir las medidas disciplinarias en un 30% al segundo semestre",
        "responsable": "Encargada de convivencia",
        "fecha_inicio": "2026-03-15",
        "fecha_fin": "2026-10-30",
        "presupuesto_clp": 250000,
        "requiere_evidencia": True,
        **cambios,
    }
    return cliente.post(
        f"{BASE}/{establecimiento}/pme/acciones", json=datos, headers=headers
    )


def test_crear_listar_y_auditar_accion(cliente_bd: TestClient) -> None:
    establecimiento, anio = _preparar(cliente_bd)

    creada = _crear(cliente_bd, establecimiento, anio)
    assert creada.status_code == 201, creada.text
    cuerpo = creada.json()
    assert cuerpo["codigo_estandar"] == "8.2"
    assert cuerpo["meta"].startswith("Reducir")
    assert cuerpo["presupuesto_clp"] == 250000
    assert cuerpo["requiere_evidencia"] is True
    assert cuerpo["fecha_inicio"] == "2026-03-15"

    listado = cliente_bd.get(
        f"{BASE}/{establecimiento}/pme/acciones",
        params={"anio_escolar_id": anio},
    )
    assert listado.status_code == 200
    assert [accion["id"] for accion in listado.json()] == [cuerpo["id"]]

    filtrado = cliente_bd.get(
        f"{BASE}/{establecimiento}/pme/acciones",
        params={"anio_escolar_id": anio, "codigo_estandar": "1.1"},
    )
    assert filtrado.json() == []

    acciones = {
        fila["accion"]
        for fila in cliente_bd.get(
            "/api/auditoria", params={"establecimiento_id": establecimiento}
        ).json()
    }
    assert "pme.accion.creada" in acciones


def test_la_accion_exige_un_estandar_seleccionado(cliente_bd: TestClient) -> None:
    establecimiento, anio = _preparar(cliente_bd)

    no_seleccionado = _crear(cliente_bd, establecimiento, anio, codigo="2.1")
    inexistente = _crear(cliente_bd, establecimiento, anio, codigo="99.9")

    assert no_seleccionado.status_code == 409
    assert "no está seleccionado" in no_seleccionado.json()["detail"]
    assert inexistente.status_code == 404


def test_validaciones_de_la_accion(cliente_bd: TestClient) -> None:
    establecimiento, anio = _preparar(cliente_bd)

    fechas = _crear(
        cliente_bd,
        establecimiento,
        anio,
        fecha_inicio="2026-10-01",
        fecha_fin="2026-03-01",
    )
    presupuesto = _crear(cliente_bd, establecimiento, anio, presupuesto_clp=-10)
    nombre_corto = _crear(cliente_bd, establecimiento, anio, nombre="x")
    responsable_corto = _crear(cliente_bd, establecimiento, anio, responsable="")

    assert fechas.status_code == 422
    assert "anterior" in fechas.json()["detail"]
    assert presupuesto.status_code == 422
    assert nombre_corto.status_code == 422
    assert responsable_corto.status_code == 422


def test_actualizar_accion(cliente_bd: TestClient) -> None:
    establecimiento, anio = _preparar(cliente_bd)
    creada = _crear(cliente_bd, establecimiento, anio).json()

    actualizada = cliente_bd.patch(
        f"{BASE}/{establecimiento}/pme/acciones/{creada['id']}",
        json={
            "nombre": "Taller de convivencia 2026",
            "meta": "Reducir las medidas disciplinarias en un 40%",
            "presupuesto_clp": 300000,
            "requiere_evidencia": False,
            "codigo_estandar": "1.1",
        },
    )
    assert actualizada.status_code == 200, actualizada.text
    cuerpo = actualizada.json()
    assert cuerpo["nombre"] == "Taller de convivencia 2026"
    assert cuerpo["presupuesto_clp"] == 300000
    assert cuerpo["requiere_evidencia"] is False
    assert cuerpo["codigo_estandar"] == "1.1"

    no_seleccionado = cliente_bd.patch(
        f"{BASE}/{establecimiento}/pme/acciones/{creada['id']}",
        json={"codigo_estandar": "2.1"},
    )
    assert no_seleccionado.status_code == 409


def test_eliminar_accion(cliente_bd: TestClient) -> None:
    establecimiento, anio = _preparar(cliente_bd)
    creada = _crear(cliente_bd, establecimiento, anio).json()

    assert (
        cliente_bd.delete(
            f"{BASE}/{establecimiento}/pme/acciones/{creada['id']}"
        ).status_code
        == 204
    )
    assert (
        cliente_bd.get(
            f"{BASE}/{establecimiento}/pme/acciones",
            params={"anio_escolar_id": anio},
        ).json()
        == []
    )
    assert (
        cliente_bd.delete(
            f"{BASE}/{establecimiento}/pme/acciones/{creada['id']}"
        ).status_code
        == 404
    )


def test_un_anio_cerrado_bloquea_las_acciones(cliente_bd: TestClient) -> None:
    establecimiento, anio = _preparar(cliente_bd)
    creada = _crear(cliente_bd, establecimiento, anio).json()
    assert cliente_bd.post(f"{BASE}/{establecimiento}/anios/{anio}/cerrar").status_code == 200

    assert _crear(cliente_bd, establecimiento, anio).status_code == 409
    assert (
        cliente_bd.patch(
            f"{BASE}/{establecimiento}/pme/acciones/{creada['id']}",
            json={"nombre": "Otra cosa"},
        ).status_code
        == 409
    )
    assert (
        cliente_bd.delete(
            f"{BASE}/{establecimiento}/pme/acciones/{creada['id']}"
        ).status_code
        == 409
    )
    # La lectura sigue disponible.
    assert len(
        cliente_bd.get(
            f"{BASE}/{establecimiento}/pme/acciones",
            params={"anio_escolar_id": anio},
        ).json()
    ) == 1


def test_no_se_retira_un_estandar_con_acciones(cliente_bd: TestClient) -> None:
    establecimiento, anio = _preparar(cliente_bd)
    creada = _crear(cliente_bd, establecimiento, anio, codigo="8.2").json()

    bloqueado = cliente_bd.delete(
        f"{BASE}/{establecimiento}/pme/estandares/8.2",
        params={"anio_escolar_id": anio},
    )
    assert bloqueado.status_code == 409
    assert "acciones" in bloqueado.json()["detail"]

    assert (
        cliente_bd.delete(
            f"{BASE}/{establecimiento}/pme/acciones/{creada['id']}"
        ).status_code
        == 204
    )
    assert (
        cliente_bd.delete(
            f"{BASE}/{establecimiento}/pme/estandares/8.2",
            params={"anio_escolar_id": anio},
        ).status_code
        == 204
    )


def test_las_acciones_no_cruzan_establecimientos(cliente_bd: TestClient) -> None:
    a, anio_a = _preparar(cliente_bd, "Liceo A")
    b, anio_b = _preparar(cliente_bd, "Liceo B")
    creada = _crear(cliente_bd, a, anio_a).json()

    assert (
        cliente_bd.get(
            f"{BASE}/{b}/pme/acciones", params={"anio_escolar_id": anio_b}
        ).json()
        == []
    )
    assert (
        cliente_bd.patch(
            f"{BASE}/{b}/pme/acciones/{creada['id']}",
            json={"nombre": "Robada"},
        ).status_code
        == 404
    )
    assert (
        cliente_bd.delete(f"{BASE}/{b}/pme/acciones/{creada['id']}").status_code
        == 404
    )


def test_el_anio_debe_ser_del_establecimiento(cliente_bd: TestClient) -> None:
    _, anio = _preparar(cliente_bd, "Liceo A")
    otro, _ = _preparar(cliente_bd, "Liceo B")

    respuesta = cliente_bd.get(
        f"{BASE}/{otro}/pme/acciones", params={"anio_escolar_id": anio}
    )

    assert respuesta.status_code == 404


def test_permisos_de_acciones(cliente_bd: TestClient) -> None:
    establecimiento, anio = _preparar(cliente_bd)
    docente = _usuario_con_rol(
        cliente_bd, establecimiento, "docente.acciones@liceo.cl", "DOCENTE"
    )
    utp = _usuario_con_rol(
        cliente_bd, establecimiento, "utp.acciones@liceo.cl", "UTP"
    )

    assert (
        cliente_bd.get(
            f"{BASE}/{establecimiento}/pme/acciones",
            params={"anio_escolar_id": anio},
            headers=docente,
        ).status_code
        == 403
    )
    assert _crear(
        cliente_bd, establecimiento, anio, headers=docente
    ).status_code == 403

    creada = cliente_bd.post(
        f"{BASE}/{establecimiento}/pme/acciones",
        json={
            "anio_escolar_id": anio,
            "codigo_estandar": "8.2",
            "nombre": "Acción UTP",
            "meta": "Meta de prueba",
            "responsable": "UTP",
        },
        headers=utp,
    )
    assert creada.status_code == 201, creada.text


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
