"""Pruebas de planes locales, reuniones, acuerdos y asistencia (T2.4)."""

from __future__ import annotations

from conftest import cabecera_de, crear_usuario_en_bd
from fastapi.testclient import TestClient

BASE = "/api/establecimientos"
RUT_VALIDO = "12345678-5"


def _preparar(cliente: TestClient, nombre: str = "Liceo Planes") -> tuple[str, str]:
    establecimiento = cliente.post(
        "/api/establecimientos", json={"nombre": nombre}
    ).json()["id"]
    anio = cliente.post(
        f"{BASE}/{establecimiento}/anios", json={"nombre": "2026"}
    ).json()["id"]
    assert cliente.post(f"{BASE}/{establecimiento}/anios/{anio}/activar").status_code == 200
    return str(establecimiento), str(anio)


def _crear_plan(cliente: TestClient, establecimiento: str, anio: str, **cambios: object):
    datos = {
        "anio_escolar_id": anio,
        "nombre": "Plan local de convivencia",
        "descripcion": "Plan de trabajo del consejo",
        **cambios,
    }
    return cliente.post(f"{BASE}/{establecimiento}/planes-locales", json=datos)


def _crear_reunion(
    cliente: TestClient, establecimiento: str, plan_id: str, **cambios: object
):
    datos = {
        "titulo": "Reunión mensual de gestión",
        "fecha": "2026-04-10",
        "descripcion": "Primera reunión del año",
        **cambios,
    }
    return cliente.post(
        f"{BASE}/{establecimiento}/planes-locales/{plan_id}/reuniones", json=datos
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


def test_plan_local_crud_y_auditoria(cliente_bd: TestClient) -> None:
    establecimiento, anio = _preparar(cliente_bd)

    creado = _crear_plan(cliente_bd, establecimiento, anio)
    assert creado.status_code == 201, creado.text
    plan = creado.json()

    listado = cliente_bd.get(
        f"{BASE}/{establecimiento}/planes-locales",
        params={"anio_escolar_id": anio},
    )
    assert [fila["id"] for fila in listado.json()] == [plan["id"]]

    actualizado = cliente_bd.patch(
        f"{BASE}/{establecimiento}/planes-locales/{plan['id']}",
        json={"nombre": "Plan local 2026", "descripcion": "Ajustado"},
    )
    assert actualizado.status_code == 200
    assert actualizado.json()["nombre"] == "Plan local 2026"

    acciones = {
        fila["accion"]
        for fila in cliente_bd.get(
            "/api/auditoria", params={"establecimiento_id": establecimiento}
        ).json()
    }
    assert {"plan_local.creado", "plan_local.actualizado"} <= acciones

    assert (
        cliente_bd.delete(
            f"{BASE}/{establecimiento}/planes-locales/{plan['id']}"
        ).status_code
        == 204
    )


def test_plan_local_nombre_unico_por_anio(cliente_bd: TestClient) -> None:
    establecimiento, anio = _preparar(cliente_bd)
    assert _crear_plan(cliente_bd, establecimiento, anio).status_code == 201

    repetido = _crear_plan(cliente_bd, establecimiento, anio)

    assert repetido.status_code == 409
    assert "Ya existe un plan" in repetido.json()["detail"]


def test_anio_ajeno_y_cerrado_en_planes(cliente_bd: TestClient) -> None:
    _, anio = _preparar(cliente_bd, "Liceo A")
    otro, _ = _preparar(cliente_bd, "Liceo B")

    ajeno = cliente_bd.get(
        f"{BASE}/{otro}/planes-locales", params={"anio_escolar_id": anio}
    )
    assert ajeno.status_code == 404

    establecimiento, anio_b = _preparar(cliente_bd, "Liceo C")
    plan = _crear_plan(cliente_bd, establecimiento, anio_b).json()
    assert cliente_bd.post(f"{BASE}/{establecimiento}/anios/{anio_b}/cerrar").status_code == 200

    assert _crear_plan(cliente_bd, establecimiento, anio_b, nombre="Otro plan").status_code == 409
    assert (
        cliente_bd.patch(
            f"{BASE}/{establecimiento}/planes-locales/{plan['id']}",
            json={"nombre": "Otro"},
        ).status_code
        == 409
    )
    assert (
        cliente_bd.delete(
            f"{BASE}/{establecimiento}/planes-locales/{plan['id']}"
        ).status_code
        == 409
    )


def test_reuniones_crud_y_borrado_de_plan(cliente_bd: TestClient) -> None:
    establecimiento, anio = _preparar(cliente_bd)
    plan = _crear_plan(cliente_bd, establecimiento, anio).json()

    creada = _crear_reunion(cliente_bd, establecimiento, plan["id"])
    assert creada.status_code == 201, creada.text
    reunion = creada.json()
    assert reunion["sesion_publica_id"] is None

    listado = cliente_bd.get(
        f"{BASE}/{establecimiento}/planes-locales/{plan['id']}/reuniones"
    )
    assert [fila["id"] for fila in listado.json()] == [reunion["id"]]

    actualizada = cliente_bd.patch(
        f"{BASE}/{establecimiento}/reuniones/{reunion['id']}",
        json={"titulo": "Reunión de abril", "fecha": "2026-04-17"},
    )
    assert actualizada.status_code == 200
    assert actualizada.json()["titulo"] == "Reunión de abril"

    bloqueado = cliente_bd.delete(
        f"{BASE}/{establecimiento}/planes-locales/{plan['id']}"
    )
    assert bloqueado.status_code == 409

    assert (
        cliente_bd.delete(
            f"{BASE}/{establecimiento}/reuniones/{reunion['id']}"
        ).status_code
        == 204
    )
    assert (
        cliente_bd.delete(
            f"{BASE}/{establecimiento}/planes-locales/{plan['id']}"
        ).status_code
        == 204
    )


def test_reunion_genera_acceso_publico_y_asistencia_con_evidencia(
    cliente_bd: TestClient,
) -> None:
    establecimiento, anio = _preparar(cliente_bd)
    plan = _crear_plan(cliente_bd, establecimiento, anio).json()
    reunion = _crear_reunion(cliente_bd, establecimiento, plan["id"]).json()

    acceso = cliente_bd.post(
        f"{BASE}/{establecimiento}/reuniones/{reunion['id']}/acceso",
        json={"minutos_vigencia": 60},
    )
    assert acceso.status_code == 201, acceso.text
    datos = acceso.json()
    assert datos["token"]

    actividad = cliente_bd.get(f"/api/publico/{datos['token']}")
    assert actividad.status_code == 200
    assert actividad.json()["tipo"] == "REUNION"
    assert "Asistencia" in actividad.json()["titulo"]

    firma = cliente_bd.post(
        f"/api/publico/{datos['token']}/registros",
        json={"run": RUT_VALIDO, "nombre": "Ana Pérez"},
    )
    assert firma.status_code == 201, firma.text
    evidencia = firma.json()["evidencia"]
    assert (
        cliente_bd.get(f"/api/publico/evidencias/{evidencia['id']}").json()["integra"]
        is True
    )

    # La reunión quedó enlazada a la sesión pública.
    reuniones = cliente_bd.get(
        f"{BASE}/{establecimiento}/planes-locales/{plan['id']}/reuniones"
    ).json()
    assert reuniones[0]["sesion_publica_id"] == datos["sesion_publica_id"]

    # Un segundo enlace para la misma reunión se rechaza (uno por reunión).
    segundo = cliente_bd.post(
        f"{BASE}/{establecimiento}/reuniones/{reunion['id']}/acceso", json={}
    )
    assert segundo.status_code == 409
    assert "ya tiene un enlace" in segundo.json()["detail"]

    # Con asistencias firmadas, la reunión no se elimina.
    bloqueado = cliente_bd.delete(f"{BASE}/{establecimiento}/reuniones/{reunion['id']}")
    assert bloqueado.status_code == 409
    assert "asistencias" in bloqueado.json()["detail"]


def test_acuerdos_de_reunion(cliente_bd: TestClient) -> None:
    establecimiento, anio = _preparar(cliente_bd)
    plan = _crear_plan(cliente_bd, establecimiento, anio).json()
    reunion = _crear_reunion(cliente_bd, establecimiento, plan["id"]).json()

    creado = cliente_bd.post(
        f"{BASE}/{establecimiento}/reuniones/{reunion['id']}/acuerdos",
        json={
            "texto": "Realizar jornada de convivencia en mayo",
            "responsable": "Encargada de convivencia",
            "fecha_compromiso": "2026-05-15",
        },
    )
    assert creado.status_code == 201, creado.text
    acuerdo = creado.json()
    assert acuerdo["responsable"] == "Encargada de convivencia"

    listado = cliente_bd.get(
        f"{BASE}/{establecimiento}/reuniones/{reunion['id']}/acuerdos"
    )
    assert [fila["id"] for fila in listado.json()] == [acuerdo["id"]]

    bloqueado = cliente_bd.delete(f"{BASE}/{establecimiento}/reuniones/{reunion['id']}")
    assert bloqueado.status_code == 409
    assert "acuerdos" in bloqueado.json()["detail"]

    assert (
        cliente_bd.delete(
            f"{BASE}/{establecimiento}/reuniones/{reunion['id']}/acuerdos/{acuerdo['id']}"
        ).status_code
        == 204
    )
    assert (
        cliente_bd.delete(f"{BASE}/{establecimiento}/reuniones/{reunion['id']}").status_code
        == 204
    )


def test_planes_no_cruzan_establecimientos(cliente_bd: TestClient) -> None:
    a, anio_a = _preparar(cliente_bd, "Liceo A")
    b, anio_b = _preparar(cliente_bd, "Liceo B")
    plan_a = _crear_plan(cliente_bd, a, anio_a).json()

    assert (
        cliente_bd.get(
            f"{BASE}/{b}/planes-locales", params={"anio_escolar_id": anio_b}
        ).json()
        == []
    )
    assert (
        cliente_bd.patch(
            f"{BASE}/{b}/planes-locales/{plan_a['id']}", json={"nombre": "Ajeno"}
        ).status_code
        == 404
    )
    assert (
        cliente_bd.get(
            f"{BASE}/{b}/planes-locales/{plan_a['id']}/reuniones"
        ).status_code
        == 404
    )


def test_permisos_de_planes(cliente_bd: TestClient) -> None:
    establecimiento, anio = _preparar(cliente_bd)
    docente = _usuario_con_rol(
        cliente_bd, establecimiento, "docente.planes@liceo.cl", "DOCENTE"
    )
    utp = _usuario_con_rol(
        cliente_bd, establecimiento, "utp.planes@liceo.cl", "UTP"
    )

    assert cliente_bd.get(
        f"{BASE}/{establecimiento}/planes-locales",
        params={"anio_escolar_id": anio},
        headers=docente,
    ).status_code == 403
    assert cliente_bd.post(
        f"{BASE}/{establecimiento}/planes-locales",
        json={"anio_escolar_id": anio, "nombre": "Plan docente"},
        headers=docente,
    ).status_code == 403

    creado = cliente_bd.post(
        f"{BASE}/{establecimiento}/planes-locales",
        json={"anio_escolar_id": anio, "nombre": "Plan UTP"},
        headers=utp,
    )
    assert creado.status_code == 201, creado.text
