"""Pruebas de cursos del año escolar (T2.0.1)."""

from __future__ import annotations

from conftest import cabecera_de, crear_usuario_en_bd
from fastapi.testclient import TestClient

BASE = "/api/establecimientos"


def _preparar(cliente: TestClient, nombre: str = "Liceo Cursos") -> tuple[str, str]:
    establecimiento = cliente.post(
        "/api/establecimientos", json={"nombre": nombre}
    ).json()["id"]
    anio = cliente.post(
        f"{BASE}/{establecimiento}/anios", json={"nombre": "2026"}
    ).json()["id"]
    activar = cliente.post(f"{BASE}/{establecimiento}/anios/{anio}/activar")
    assert activar.status_code == 200, activar.text
    return str(establecimiento), str(anio)


def _crear(
    cliente: TestClient,
    establecimiento: str,
    anio: str,
    nombre: str = "1° Medio A",
    **cambios: object,
) -> dict:
    respuesta = cliente.post(
        f"{BASE}/{establecimiento}/cursos",
        json={"anio_escolar_id": anio, "nombre": nombre, **cambios},
    )
    assert respuesta.status_code == 201, respuesta.text
    return respuesta.json()


def _usuario_con_rol(
    cliente: TestClient, establecimiento: str, correo: str, rol: str
) -> dict[str, str]:
    usuario = crear_usuario_en_bd(
        cliente, nombre=rol.title(), correo=correo, clave="clave12345"
    )
    asignar = cliente.post(
        f"{BASE}/{establecimiento}/usuarios/{usuario}/roles", json={"rol": rol}
    )
    assert asignar.status_code == 204, asignar.text
    return cabecera_de(cliente, correo, "clave12345")


def test_crear_curso_y_listarlo_por_anio(cliente_bd: TestClient) -> None:
    establecimiento, anio = _preparar(cliente_bd)

    creado = _crear(cliente_bd, establecimiento, anio, nivel="1° Medio")

    assert creado["nombre"] == "1° Medio A"
    assert creado["nivel"] == "1° Medio"
    assert creado["anio_escolar_id"] == anio

    listado = cliente_bd.get(
        f"{BASE}/{establecimiento}/cursos", params={"anio_escolar_id": anio}
    )
    assert listado.status_code == 200
    assert [curso["id"] for curso in listado.json()] == [creado["id"]]

    acciones = {
        fila["accion"]
        for fila in cliente_bd.get(
            "/api/auditoria", params={"establecimiento_id": establecimiento}
        ).json()
    }
    assert "curso.creado" in acciones


def test_el_nombre_es_unico_dentro_del_anio(cliente_bd: TestClient) -> None:
    establecimiento, anio = _preparar(cliente_bd)
    _crear(cliente_bd, establecimiento, anio)

    repetido = cliente_bd.post(
        f"{BASE}/{establecimiento}/cursos",
        json={"anio_escolar_id": anio, "nombre": "1° Medio A"},
    )

    assert repetido.status_code == 409
    assert "Ya existe un curso" in repetido.json()["detail"]


def test_el_mismo_nombre_sirve_en_otro_anio(cliente_bd: TestClient) -> None:
    establecimiento, anio = _preparar(cliente_bd)
    otro = cliente_bd.post(
        f"{BASE}/{establecimiento}/anios", json={"nombre": "2027"}
    ).json()["id"]
    _crear(cliente_bd, establecimiento, anio)

    segundo = cliente_bd.post(
        f"{BASE}/{establecimiento}/cursos",
        json={"anio_escolar_id": otro, "nombre": "1° Medio A"},
    )

    assert segundo.status_code == 201, segundo.text


def test_el_anio_debe_pertenecer_al_establecimiento(cliente_bd: TestClient) -> None:
    _, anio = _preparar(cliente_bd, "Liceo A")
    otro, _ = _preparar(cliente_bd, "Liceo B")

    respuesta = cliente_bd.post(
        f"{BASE}/{otro}/cursos",
        json={"anio_escolar_id": anio, "nombre": "Curso ajeno"},
    )

    assert respuesta.status_code == 404


def test_los_cursos_no_se_filtran_entre_establecimientos(
    cliente_bd: TestClient,
) -> None:
    a, anio_a = _preparar(cliente_bd, "Liceo A")
    b, _ = _preparar(cliente_bd, "Liceo B")
    _crear(cliente_bd, a, anio_a, nombre="Solo en A")

    en_b = cliente_bd.get(f"{BASE}/{b}/cursos")

    assert en_b.status_code == 200
    assert en_b.json() == []


def test_actualizar_curso_y_detectar_duplicados(cliente_bd: TestClient) -> None:
    establecimiento, anio = _preparar(cliente_bd)
    creado = _crear(cliente_bd, establecimiento, anio)
    _crear(cliente_bd, establecimiento, anio, nombre="1° Medio B")

    actualizado = cliente_bd.patch(
        f"{BASE}/{establecimiento}/cursos/{creado['id']}",
        json={"nombre": "1° Medio A (bis)", "nivel": "1° Medio"},
    )
    assert actualizado.status_code == 200, actualizado.text
    assert actualizado.json()["nombre"] == "1° Medio A (bis)"
    assert actualizado.json()["nivel"] == "1° Medio"

    duplicado = cliente_bd.patch(
        f"{BASE}/{establecimiento}/cursos/{creado['id']}",
        json={"nombre": "1° Medio B"},
    )
    assert duplicado.status_code == 409


def test_eliminar_curso(cliente_bd: TestClient) -> None:
    establecimiento, anio = _preparar(cliente_bd)
    creado = _crear(cliente_bd, establecimiento, anio)

    borrado = cliente_bd.delete(
        f"{BASE}/{establecimiento}/cursos/{creado['id']}"
    )

    assert borrado.status_code == 204
    assert cliente_bd.get(
        f"{BASE}/{establecimiento}/cursos", params={"anio_escolar_id": anio}
    ).json() == []


def test_un_anio_cerrado_no_admite_cambios(cliente_bd: TestClient) -> None:
    establecimiento, anio = _preparar(cliente_bd)
    cerrar = cliente_bd.post(f"{BASE}/{establecimiento}/anios/{anio}/cerrar")
    assert cerrar.status_code == 200, cerrar.text

    respuesta = cliente_bd.post(
        f"{BASE}/{establecimiento}/cursos",
        json={"anio_escolar_id": anio, "nombre": "Curso tardío"},
    )

    assert respuesta.status_code == 409
    assert "cerrado" in respuesta.json()["detail"]


def test_docente_lee_pero_no_gestiona_y_utp_gestiona(
    cliente_bd: TestClient,
) -> None:
    establecimiento, anio = _preparar(cliente_bd)
    docente = _usuario_con_rol(
        cliente_bd, establecimiento, "docente.cursos@liceo.cl", "DOCENTE"
    )
    utp = _usuario_con_rol(
        cliente_bd, establecimiento, "utp.cursos@liceo.cl", "UTP"
    )

    assert cliente_bd.get(
        f"{BASE}/{establecimiento}/cursos", headers=docente
    ).status_code == 200
    assert cliente_bd.post(
        f"{BASE}/{establecimiento}/cursos",
        json={"anio_escolar_id": anio, "nombre": "Curso docente"},
        headers=docente,
    ).status_code == 403

    creado = cliente_bd.post(
        f"{BASE}/{establecimiento}/cursos",
        json={"anio_escolar_id": anio, "nombre": "Curso UTP"},
        headers=utp,
    )
    assert creado.status_code == 201, creado.text
