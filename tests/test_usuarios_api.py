"""Pruebas de administración de usuarios (F1.5)."""

from __future__ import annotations

from conftest import cabecera_de, crear_usuario_en_bd
from fastapi.testclient import TestClient


def test_listar_usuarios_exige_sesion_y_permiso(api_bd: TestClient) -> None:
    assert api_bd.get("/api/usuarios").status_code == 401

    usuario = crear_usuario_en_bd(
        api_bd, nombre="Docente", correo="doc@liceo.cl", clave="docente123"
    )
    assert usuario
    cabecera = cabecera_de(api_bd, "doc@liceo.cl", "docente123")

    # Autenticado, pero sin rol: no tiene `usuarios.leer`.
    assert api_bd.get("/api/usuarios", headers=cabecera).status_code == 403


def test_crear_usuario(cliente_bd: TestClient) -> None:
    respuesta = cliente_bd.post(
        "/api/usuarios",
        json={"nombre": "María Docente", "correo": "maria@liceo.cl", "clave": "maria1234"},
    )

    assert respuesta.status_code == 201, respuesta.text
    cuerpo = respuesta.json()
    assert cuerpo["correo"] == "maria@liceo.cl"
    assert cuerpo["activo"] is True

    listado = cliente_bd.get("/api/usuarios")
    assert listado.status_code == 200
    assert "maria@liceo.cl" in [fila["correo"] for fila in listado.json()]


def test_correo_duplicado_devuelve_409(cliente_bd: TestClient) -> None:
    datos = {"nombre": "Repetido", "correo": "rep@liceo.cl", "clave": "repetida1"}

    assert cliente_bd.post("/api/usuarios", json=datos).status_code == 201
    segunda = cliente_bd.post("/api/usuarios", json=datos)

    assert segunda.status_code == 409


def test_clave_corta_devuelve_422(cliente_bd: TestClient) -> None:
    respuesta = cliente_bd.post(
        "/api/usuarios",
        json={"nombre": "Corta", "correo": "corta@liceo.cl", "clave": "123"},
    )

    assert respuesta.status_code == 422


def test_desactivar_revoca_las_sesiones(cliente_bd: TestClient) -> None:
    creado = cliente_bd.post(
        "/api/usuarios",
        json={"nombre": "Temporal", "correo": "temp@liceo.cl", "clave": "temporal1"},
    ).json()

    sesion = cliente_bd.post(
        "/api/auth/login", json={"correo": "temp@liceo.cl", "clave": "temporal1"}
    ).json()

    desactivado = cliente_bd.patch(
        f"/api/usuarios/{creado['id']}", json={"activo": False}
    )
    assert desactivado.status_code == 200
    assert desactivado.json()["activo"] is False

    # No puede volver a entrar.
    assert cliente_bd.post(
        "/api/auth/login", json={"correo": "temp@liceo.cl", "clave": "temporal1"}
    ).status_code == 401

    # Y su refresh ya no sirve.
    assert cliente_bd.post(
        "/api/auth/refresh", json={"refresh_token": sesion["refresh_token"]}
    ).status_code == 401


def test_crear_usuario_queda_auditado(cliente_bd: TestClient) -> None:
    from conftest import fabrica_de
    from sqlalchemy import text

    from prismapme.infrastructure.db.unit_of_work import UnitOfWork

    cliente_bd.post(
        "/api/usuarios",
        json={"nombre": "Auditada", "correo": "auditada@liceo.cl", "clave": "auditada1"},
    )

    with UnitOfWork(fabrica_de(cliente_bd)) as uow:
        filas = uow.requiere_sesion().execute(
            text(
                "select accion, detalle from audit_logs where accion = 'usuario.creado'"
            )
        ).all()

    assert len(filas) == 1
    assert "auditada@liceo.cl" in filas[0][1]


def test_usuario_desactivado_no_puede_usar_su_token(cliente_bd: TestClient) -> None:
    creado = cliente_bd.post(
        "/api/usuarios",
        json={"nombre": "Bloqueado", "correo": "bloq@liceo.cl", "clave": "bloqueado1"},
    ).json()
    tokens = cliente_bd.post(
        "/api/auth/login", json={"correo": "bloq@liceo.cl", "clave": "bloqueado1"}
    ).json()

    cliente_bd.patch(f"/api/usuarios/{creado['id']}", json={"activo": False})

    respuesta = cliente_bd.get(
        "/api/auth/yo",
        headers={"Authorization": f"Bearer {tokens['access_token']}"},
    )
    assert respuesta.status_code == 401
