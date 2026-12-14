"""Pruebas de apoderados y vínculo estudiante-apoderado (T2.0.3)."""

from __future__ import annotations

from conftest import cabecera_de, crear_usuario_en_bd
from fastapi.testclient import TestClient

from prismapme.domain.nucleo.rut import calcular_dv

BASE = "/api/establecimientos"


def _rut(numero: int) -> str:
    cuerpo = f"{numero:08d}"
    return f"{cuerpo}-{calcular_dv(cuerpo)}"


def _preparar(cliente: TestClient, nombre: str = "Liceo Apoderados") -> tuple[str, str, str]:
    establecimiento = cliente.post(
        "/api/establecimientos", json={"nombre": nombre}
    ).json()["id"]
    anio = cliente.post(
        f"{BASE}/{establecimiento}/anios", json={"nombre": "2026"}
    ).json()["id"]
    assert cliente.post(f"{BASE}/{establecimiento}/anios/{anio}/activar").status_code == 200
    curso = cliente.post(
        f"{BASE}/{establecimiento}/cursos",
        json={"anio_escolar_id": anio, "nombre": "1° Medio A", "nivel": "1° Medio"},
    ).json()["id"]
    return str(establecimiento), str(anio), str(curso)


def _crear_estudiante(
    cliente: TestClient, establecimiento: str, anio: str, curso: str, numero: int
) -> dict:
    respuesta = cliente.post(
        f"{BASE}/{establecimiento}/estudiantes",
        json={
            "anio_escolar_id": anio,
            "curso_id": curso,
            "run": _rut(numero),
            "nombres": "Ana",
            "apellidos": "Pérez",
        },
    )
    assert respuesta.status_code == 201, respuesta.text
    return respuesta.json()


def _crear_apoderado(
    cliente: TestClient,
    establecimiento: str,
    *,
    numero: int = 30_000_001,
    nombres: str = "María",
    apellidos: str = "González",
    **extras: object,
) -> dict:
    respuesta = cliente.post(
        f"{BASE}/{establecimiento}/apoderados",
        json={
            "run": _rut(numero),
            "nombres": nombres,
            "apellidos": apellidos,
            **extras,
        },
    )
    assert respuesta.status_code == 201, respuesta.text
    return respuesta.json()


def _vincular(
    cliente: TestClient,
    establecimiento: str,
    estudiante: str,
    apoderado: str,
    parentesco: str = "Madre",
    es_titular: bool = False,
    headers: dict[str, str] | None = None,
):
    return cliente.post(
        f"{BASE}/{establecimiento}/estudiantes/{estudiante}/apoderados",
        json={
            "apoderado_id": apoderado,
            "parentesco": parentesco,
            "es_titular": es_titular,
        },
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


def test_crear_listar_y_buscar_apoderados(cliente_bd: TestClient) -> None:
    establecimiento, _, _ = _preparar(cliente_bd)
    run = _rut(30_000_001)
    con_puntos = f"{run[0:2]}.{run[2:5]}.{run[5:8]}-{run[9:]}"

    creado = cliente_bd.post(
        f"{BASE}/{establecimiento}/apoderados",
        json={
            "run": con_puntos,
            "nombres": "María  José",
            "apellidos": "González",
            "correo": "MARIA@Correo.CL",
            "telefono": "+56 9 1234 5678",
        },
    )
    assert creado.status_code == 201, creado.text
    cuerpo = creado.json()
    assert cuerpo["run"] == run
    assert cuerpo["nombres"] == "María José"
    assert cuerpo["correo"] == "maria@correo.cl"
    assert cuerpo["telefono"] == "+56 9 1234 5678"

    listado = cliente_bd.get(
        f"{BASE}/{establecimiento}/apoderados", params={"buscar": "gonzález"}
    )
    assert [fila["id"] for fila in listado.json()] == [cuerpo["id"]]

    acciones = {
        fila["accion"]
        for fila in cliente_bd.get(
            "/api/auditoria", params={"establecimiento_id": establecimiento}
        ).json()
    }
    assert "apoderado.creado" in acciones


def test_validaciones_del_apoderado(cliente_bd: TestClient) -> None:
    establecimiento, _, _ = _preparar(cliente_bd)
    _crear_apoderado(cliente_bd, establecimiento)

    run_malo = cliente_bd.post(
        f"{BASE}/{establecimiento}/apoderados",
        json={
            "run": "12.345.678-9",
            "nombres": "Ana",
            "apellidos": "Soto",
        },
    )
    run_repetido = cliente_bd.post(
        f"{BASE}/{establecimiento}/apoderados",
        json={
            "run": _rut(30_000_001),
            "nombres": "Otra",
            "apellidos": "Persona",
        },
    )
    correo_malo = cliente_bd.post(
        f"{BASE}/{establecimiento}/apoderados",
        json={
            "run": _rut(30_000_099),
            "nombres": "Ana",
            "apellidos": "Soto",
            "correo": "no-es-correo",
        },
    )

    assert run_malo.status_code == 422
    assert run_repetido.status_code == 409
    assert correo_malo.status_code == 422


def test_actualizar_y_eliminar_apoderado(cliente_bd: TestClient) -> None:
    establecimiento, _, _ = _preparar(cliente_bd)
    creado = _crear_apoderado(cliente_bd, establecimiento)

    actualizado = cliente_bd.patch(
        f"{BASE}/{establecimiento}/apoderados/{creado['id']}",
        json={"apellidos": "González Rojas", "telefono": "912345678"},
    )
    assert actualizado.status_code == 200, actualizado.text
    assert actualizado.json()["apellidos"] == "González Rojas"

    assert (
        cliente_bd.delete(
            f"{BASE}/{establecimiento}/apoderados/{creado['id']}"
        ).status_code
        == 204
    )
    assert cliente_bd.get(f"{BASE}/{establecimiento}/apoderados").json() == []


def test_vincular_apoderados_y_titular_unico(cliente_bd: TestClient) -> None:
    establecimiento, anio, curso = _preparar(cliente_bd)
    estudiante = _crear_estudiante(cliente_bd, establecimiento, anio, curso, 20_000_010)
    madre = _crear_apoderado(cliente_bd, establecimiento, numero=30_000_011, nombres="Marta")
    padre = _crear_apoderado(
        cliente_bd,
        establecimiento,
        numero=30_000_012,
        nombres="Pedro",
        apellidos="González",
    )

    primero = _vincular(
        cliente_bd, establecimiento, estudiante["id"], madre["id"], "Madre", True
    )
    assert primero.status_code == 201, primero.text
    assert primero.json()["es_titular"] is True

    segundo = _vincular(
        cliente_bd, establecimiento, estudiante["id"], padre["id"], "Padre", True
    )
    assert segundo.status_code == 201, segundo.text

    listado = cliente_bd.get(
        f"{BASE}/{establecimiento}/estudiantes/{estudiante['id']}/apoderados"
    ).json()
    por_id = {fila["apoderado_id"]: fila for fila in listado}
    assert por_id[padre["id"]]["es_titular"] is True
    assert por_id[madre["id"]]["es_titular"] is False
    assert listado[0]["apoderado_id"] == padre["id"]

    repetido = _vincular(
        cliente_bd, establecimiento, estudiante["id"], madre["id"], "Madre"
    )
    assert repetido.status_code == 409


def test_apoderado_con_vinculo_no_se_elimina(cliente_bd: TestClient) -> None:
    establecimiento, anio, curso = _preparar(cliente_bd)
    estudiante = _crear_estudiante(cliente_bd, establecimiento, anio, curso, 20_000_011)
    apoderado = _crear_apoderado(cliente_bd, establecimiento)
    assert (
        _vincular(
            cliente_bd, establecimiento, estudiante["id"], apoderado["id"]
        ).status_code
        == 201
    )

    bloqueado = cliente_bd.delete(
        f"{BASE}/{establecimiento}/apoderados/{apoderado['id']}"
    )
    assert bloqueado.status_code == 409
    assert "vinculados" in bloqueado.json()["detail"]

    desvincular = cliente_bd.delete(
        f"{BASE}/{establecimiento}/estudiantes/{estudiante['id']}/apoderados/"
        f"{apoderado['id']}"
    )
    assert desvincular.status_code == 204
    assert (
        cliente_bd.delete(
            f"{BASE}/{establecimiento}/apoderados/{apoderado['id']}"
        ).status_code
        == 204
    )


def test_eliminar_estudiante_arrastra_sus_vinculos(cliente_bd: TestClient) -> None:
    establecimiento, anio, curso = _preparar(cliente_bd)
    estudiante = _crear_estudiante(cliente_bd, establecimiento, anio, curso, 20_000_012)
    apoderado = _crear_apoderado(cliente_bd, establecimiento)
    assert (
        _vincular(
            cliente_bd, establecimiento, estudiante["id"], apoderado["id"]
        ).status_code
        == 201
    )

    assert (
        cliente_bd.delete(
            f"{BASE}/{establecimiento}/estudiantes/{estudiante['id']}"
        ).status_code
        == 204
    )
    assert (
        cliente_bd.delete(
            f"{BASE}/{establecimiento}/apoderados/{apoderado['id']}"
        ).status_code
        == 204
    )


def test_vinculo_no_cruza_establecimientos(cliente_bd: TestClient) -> None:
    a, anio_a, curso_a = _preparar(cliente_bd, "Liceo A")
    b, _, _ = _preparar(cliente_bd, "Liceo B")
    estudiante_a = _crear_estudiante(cliente_bd, a, anio_a, curso_a, 20_000_013)
    apoderado_b = _crear_apoderado(cliente_bd, b, numero=30_000_020)

    cruzado = _vincular(cliente_bd, a, estudiante_a["id"], apoderado_b["id"])

    assert cruzado.status_code == 404


def test_anio_cerrado_bloquea_vinculos(cliente_bd: TestClient) -> None:
    establecimiento, anio, curso = _preparar(cliente_bd)
    estudiante = _crear_estudiante(cliente_bd, establecimiento, anio, curso, 20_000_014)
    apoderado = _crear_apoderado(cliente_bd, establecimiento)
    assert (
        _vincular(
            cliente_bd, establecimiento, estudiante["id"], apoderado["id"]
        ).status_code
        == 201
    )
    assert cliente_bd.post(f"{BASE}/{establecimiento}/anios/{anio}/cerrar").status_code == 200

    otro = _crear_apoderado(cliente_bd, establecimiento, numero=30_000_021)
    assert (
        _vincular(
            cliente_bd, establecimiento, estudiante["id"], otro["id"]
        ).status_code
        == 409
    )
    assert (
        cliente_bd.delete(
            f"{BASE}/{establecimiento}/estudiantes/{estudiante['id']}/apoderados/"
            f"{apoderado['id']}"
        ).status_code
        == 409
    )


def test_permisos_de_apoderados(cliente_bd: TestClient) -> None:
    establecimiento, anio, curso = _preparar(cliente_bd)
    estudiante = _crear_estudiante(cliente_bd, establecimiento, anio, curso, 20_000_015)
    apoderado = _crear_apoderado(cliente_bd, establecimiento)
    docente = _usuario_con_rol(
        cliente_bd, establecimiento, "docente.apoderados@liceo.cl", "DOCENTE"
    )
    utp = _usuario_con_rol(
        cliente_bd, establecimiento, "utp.apoderados@liceo.cl", "UTP"
    )

    assert cliente_bd.get(
        f"{BASE}/{establecimiento}/apoderados", headers=docente
    ).status_code == 200
    assert cliente_bd.post(
        f"{BASE}/{establecimiento}/apoderados",
        json={"run": _rut(30_000_030), "nombres": "Ana", "apellidos": "Soto"},
        headers=docente,
    ).status_code == 403
    assert _vincular(
        cliente_bd,
        establecimiento,
        estudiante["id"],
        apoderado["id"],
        headers=docente,
    ).status_code == 403

    assert _vincular(
        cliente_bd,
        establecimiento,
        estudiante["id"],
        apoderado["id"],
        headers=utp,
    ).status_code == 201
