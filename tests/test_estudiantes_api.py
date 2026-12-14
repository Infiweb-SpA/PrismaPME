"""Pruebas de estudiantes por año y curso (T2.0.2)."""

from __future__ import annotations

from conftest import cabecera_de, crear_usuario_en_bd
from fastapi.testclient import TestClient

from prismapme.domain.nucleo.rut import calcular_dv

BASE = "/api/establecimientos"


def _rut(numero: int) -> str:
    cuerpo = f"{numero:08d}"
    return f"{cuerpo}-{calcular_dv(cuerpo)}"


def _preparar(
    cliente: TestClient, nombre: str = "Liceo Nómina"
) -> tuple[str, str, str]:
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


def _crear(
    cliente: TestClient,
    establecimiento: str,
    anio: str,
    curso: str,
    run: str | None = None,
    nombres: str = "Ana",
    apellidos: str = "Pérez",
) -> dict:
    respuesta = cliente.post(
        f"{BASE}/{establecimiento}/estudiantes",
        json={
            "anio_escolar_id": anio,
            "curso_id": curso,
            "run": run or _rut(20_000_001),
            "nombres": nombres,
            "apellidos": apellidos,
        },
    )
    assert respuesta.status_code == 201, respuesta.text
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


def test_crear_estudiante_normaliza_el_run_y_audita(
    cliente_bd: TestClient,
) -> None:
    establecimiento, anio, curso = _preparar(cliente_bd)
    run = _rut(20_000_001)
    run_con_puntos = f"{run[0:2]}.{run[2:5]}.{run[5:8]}-{run[9:]}"

    creado = _crear(
        cliente_bd,
        establecimiento,
        anio,
        curso,
        run=run_con_puntos,
    )

    assert creado["run"] == run
    assert creado["curso_id"] == curso
    assert creado["nombres"] == "Ana"

    listado = cliente_bd.get(
        f"{BASE}/{establecimiento}/estudiantes",
        params={"anio_escolar_id": anio, "curso_id": curso},
    )
    assert listado.status_code == 200
    assert [fila["id"] for fila in listado.json()] == [creado["id"]]

    acciones = {
        fila["accion"]
        for fila in cliente_bd.get(
            "/api/auditoria", params={"establecimiento_id": establecimiento}
        ).json()
    }
    assert "estudiante.creado" in acciones


def test_run_invalido_devuelve_422(cliente_bd: TestClient) -> None:
    establecimiento, anio, curso = _preparar(cliente_bd)

    respuesta = cliente_bd.post(
        f"{BASE}/{establecimiento}/estudiantes",
        json={
            "anio_escolar_id": anio,
            "curso_id": curso,
            "run": "12.345.678-9",
            "nombres": "Ana",
            "apellidos": "Pérez",
        },
    )

    assert respuesta.status_code == 422
    assert "RUN no es válido" in respuesta.json()["detail"]


def test_run_unico_dentro_del_anio_pero_repetible_en_otro(
    cliente_bd: TestClient,
) -> None:
    establecimiento, anio, curso = _preparar(cliente_bd)
    run = _rut(20_000_002)
    _crear(cliente_bd, establecimiento, anio, curso, run=run)

    repetido = cliente_bd.post(
        f"{BASE}/{establecimiento}/estudiantes",
        json={
            "anio_escolar_id": anio,
            "curso_id": curso,
            "run": run,
            "nombres": "Otra",
            "apellidos": "Persona",
        },
    )
    assert repetido.status_code == 409

    otro_anio = cliente_bd.post(
        f"{BASE}/{establecimiento}/anios", json={"nombre": "2027"}
    ).json()["id"]
    otro_curso = cliente_bd.post(
        f"{BASE}/{establecimiento}/cursos",
        json={"anio_escolar_id": otro_anio, "nombre": "1° Medio A"},
    ).json()["id"]
    en_otro = cliente_bd.post(
        f"{BASE}/{establecimiento}/estudiantes",
        json={
            "anio_escolar_id": otro_anio,
            "curso_id": otro_curso,
            "run": run,
            "nombres": "Ana",
            "apellidos": "Pérez",
        },
    )
    assert en_otro.status_code == 201, en_otro.text


def test_el_curso_debe_ser_del_mismo_anio_y_establecimiento(
    cliente_bd: TestClient,
) -> None:
    establecimiento, anio, _ = _preparar(cliente_bd, "Liceo A")
    otro_establecimiento, _, otro_curso = _preparar(cliente_bd, "Liceo B")
    otro_anio = cliente_bd.post(
        f"{BASE}/{establecimiento}/anios", json={"nombre": "2027"}
    ).json()["id"]

    curso_de_otro_anio = cliente_bd.post(
        f"{BASE}/{establecimiento}/cursos",
        json={"anio_escolar_id": otro_anio, "nombre": "2° Medio A"},
    ).json()["id"]
    fecha_curso = cliente_bd.post(
        f"{BASE}/{establecimiento}/estudiantes",
        json={
            "anio_escolar_id": anio,
            "curso_id": curso_de_otro_anio,
            "run": _rut(20_000_003),
            "nombres": "Ana",
            "apellidos": "Pérez",
        },
    )
    curso_ajeno = cliente_bd.post(
        f"{BASE}/{establecimiento}/estudiantes",
        json={
            "anio_escolar_id": anio,
            "curso_id": otro_curso,
            "run": _rut(20_000_003),
            "nombres": "Ana",
            "apellidos": "Pérez",
        },
    )

    assert fecha_curso.status_code == 404
    assert curso_ajeno.status_code == 404


def test_actualizar_estudiante(cliente_bd: TestClient) -> None:
    establecimiento, anio, curso = _preparar(cliente_bd)
    creado = _crear(cliente_bd, establecimiento, anio, curso)
    otro_curso = cliente_bd.post(
        f"{BASE}/{establecimiento}/cursos",
        json={"anio_escolar_id": anio, "nombre": "1° Medio B"},
    ).json()["id"]
    segundo = _crear(
        cliente_bd,
        establecimiento,
        anio,
        curso,
        run=_rut(20_000_004),
        nombres="Bruno",
        apellidos="Soto",
    )

    actualizado = cliente_bd.patch(
        f"{BASE}/{establecimiento}/estudiantes/{creado['id']}",
        json={
            "nombres": "Ana María",
            "curso_id": otro_curso,
            "run": _rut(20_000_001),
        },
    )
    assert actualizado.status_code == 200, actualizado.text
    assert actualizado.json()["nombres"] == "Ana María"
    assert actualizado.json()["curso_id"] == otro_curso

    run_duplicado = cliente_bd.patch(
        f"{BASE}/{establecimiento}/estudiantes/{creado['id']}",
        json={"run": segundo["run"]},
    )
    assert run_duplicado.status_code == 409

    run_malo = cliente_bd.patch(
        f"{BASE}/{establecimiento}/estudiantes/{creado['id']}",
        json={"run": "12.345.678-9"},
    )
    assert run_malo.status_code == 422


def test_eliminar_estudiante(cliente_bd: TestClient) -> None:
    establecimiento, anio, curso = _preparar(cliente_bd)
    creado = _crear(cliente_bd, establecimiento, anio, curso)

    borrado = cliente_bd.delete(
        f"{BASE}/{establecimiento}/estudiantes/{creado['id']}"
    )

    assert borrado.status_code == 204
    assert (
        cliente_bd.get(
            f"{BASE}/{establecimiento}/estudiantes",
            params={"anio_escolar_id": anio},
        ).json()
        == []
    )


def test_un_anio_cerrado_bloquea_a_los_estudiantes(
    cliente_bd: TestClient,
) -> None:
    establecimiento, anio, curso = _preparar(cliente_bd)
    creado = _crear(cliente_bd, establecimiento, anio, curso)
    assert cliente_bd.post(f"{BASE}/{establecimiento}/anios/{anio}/cerrar").status_code == 200

    crear = cliente_bd.post(
        f"{BASE}/{establecimiento}/estudiantes",
        json={
            "anio_escolar_id": anio,
            "curso_id": curso,
            "run": _rut(20_000_005),
            "nombres": "Tarde",
            "apellidos": "Llega",
        },
    )
    editar = cliente_bd.patch(
        f"{BASE}/{establecimiento}/estudiantes/{creado['id']}",
        json={"nombres": "Otro"},
    )
    eliminar = cliente_bd.delete(
        f"{BASE}/{establecimiento}/estudiantes/{creado['id']}"
    )

    assert crear.status_code == 409
    assert editar.status_code == 409
    assert eliminar.status_code == 409


def test_un_curso_con_estudiantes_no_se_elimina(cliente_bd: TestClient) -> None:
    establecimiento, anio, curso = _preparar(cliente_bd)
    estudiante = _crear(cliente_bd, establecimiento, anio, curso)

    bloqueado = cliente_bd.delete(f"{BASE}/{establecimiento}/cursos/{curso}")
    assert bloqueado.status_code == 409
    assert "estudiantes" in bloqueado.json()["detail"]

    assert (
        cliente_bd.delete(
            f"{BASE}/{establecimiento}/estudiantes/{estudiante['id']}"
        ).status_code
        == 204
    )
    assert cliente_bd.delete(f"{BASE}/{establecimiento}/cursos/{curso}").status_code == 204


def test_estudiantes_no_se_filtran_entre_establecimientos(
    cliente_bd: TestClient,
) -> None:
    a, anio_a, curso_a = _preparar(cliente_bd, "Liceo A")
    b, _, _ = _preparar(cliente_bd, "Liceo B")
    _crear(cliente_bd, a, anio_a, curso_a)

    assert cliente_bd.get(f"{BASE}/{b}/estudiantes").json() == []


def test_permisos_de_lectura_y_edicion(cliente_bd: TestClient) -> None:
    establecimiento, anio, curso = _preparar(cliente_bd)
    docente = _usuario_con_rol(
        cliente_bd, establecimiento, "docente.nomina@liceo.cl", "DOCENTE"
    )
    utp = _usuario_con_rol(cliente_bd, establecimiento, "utp.nomina@liceo.cl", "UTP")

    assert cliente_bd.get(
        f"{BASE}/{establecimiento}/estudiantes", headers=docente
    ).status_code == 200
    assert cliente_bd.post(
        f"{BASE}/{establecimiento}/estudiantes",
        json={
            "anio_escolar_id": anio,
            "curso_id": curso,
            "run": _rut(20_000_006),
            "nombres": "Ana",
            "apellidos": "Pérez",
        },
        headers=docente,
    ).status_code == 403

    creado = cliente_bd.post(
        f"{BASE}/{establecimiento}/estudiantes",
        json={
            "anio_escolar_id": anio,
            "curso_id": curso,
            "run": _rut(20_000_007),
            "nombres": "Bruno",
            "apellidos": "Soto",
        },
        headers=utp,
    )
    assert creado.status_code == 201, creado.text
