"""Pruebas de seguridad de sesión (F1.8).

Cubren los casos que la suite de F1.2 dejaba abiertos: refresh vencido, token
usado en el endpoint equivocado, firma con otro secreto, usuario desactivado y
logout selectivo.
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import jwt as pyjwt
import pytest
from conftest import fabrica_de
from fastapi.testclient import TestClient
from sqlalchemy import text

from prismapme.config import SECRETO_DESARROLLO
from prismapme.infrastructure.db.demo import CLAVE_ADMIN, CORREO_ADMIN
from prismapme.infrastructure.db.unit_of_work import UnitOfWork
from prismapme.infrastructure.security.tokens import hash_refresh_token

CREDENCIALES = {"correo": CORREO_ADMIN, "clave": CLAVE_ADMIN}


def _login(cliente: TestClient) -> dict[str, object]:
    respuesta = cliente.post("/api/auth/login", json=CREDENCIALES)
    assert respuesta.status_code == 200, respuesta.text
    return respuesta.json()


def _renovar(cliente: TestClient, refresh: str) -> int:
    return cliente.post(
        "/api/auth/refresh", json={"refresh_token": refresh}
    ).status_code


def test_el_refresh_vencido_no_sirve(api_bd: TestClient) -> None:
    tokens = _login(api_bd)
    with UnitOfWork(fabrica_de(api_bd)) as uow:
        uow.requiere_sesion().execute(
            text("update refresh_token set expira_en = :pasado where hash_token = :hash"),
            {
                "pasado": (datetime.now(UTC) - timedelta(minutes=1)).strftime(
                    "%Y-%m-%d %H:%M:%S.%f"
                ),
                "hash": hash_refresh_token(str(tokens["refresh_token"])),
            },
        )

    respuesta = api_bd.post(
        "/api/auth/refresh", json={"refresh_token": tokens["refresh_token"]}
    )

    assert respuesta.status_code == 401
    assert "expiró" in respuesta.json()["detail"]
    # Al detectarlo queda revocado: el segundo intento se trata como reuso.
    assert _renovar(api_bd, str(tokens["refresh_token"])) == 401


def test_el_refresh_no_se_guarda_en_claro(api_bd: TestClient) -> None:
    tokens = _login(api_bd)

    with UnitOfWork(fabrica_de(api_bd)) as uow:
        guardado = uow.requiere_sesion().execute(
            text("select hash_token from refresh_token")
        ).scalar_one()

    assert guardado != tokens["refresh_token"]
    assert guardado == hash_refresh_token(str(tokens["refresh_token"]))


def test_el_access_token_no_sirve_como_refresh(api_bd: TestClient) -> None:
    tokens = _login(api_bd)

    respuesta = api_bd.post(
        "/api/auth/refresh", json={"refresh_token": tokens["access_token"]}
    )

    assert respuesta.status_code == 401


def test_el_refresh_token_no_sirve_como_access(api_bd: TestClient) -> None:
    tokens = _login(api_bd)

    respuesta = api_bd.get(
        "/api/establecimientos",
        headers={"Authorization": f"Bearer {tokens['refresh_token']}"},
    )

    assert respuesta.status_code == 401


def test_token_con_tipo_incorrecto_devuelve_401(api_bd: TestClient) -> None:
    ahora = datetime.now(UTC)
    falsificado = pyjwt.encode(
        {
            "sub": "cualquiera",
            "type": "refresh",
            "iat": int(ahora.timestamp()),
            "exp": int((ahora + timedelta(minutes=5)).timestamp()),
        },
        SECRETO_DESARROLLO,
        algorithm="HS256",
    )

    respuesta = api_bd.get(
        "/api/establecimientos", headers={"Authorization": f"Bearer {falsificado}"}
    )

    assert respuesta.status_code == 401
    assert "acceso" in respuesta.json()["detail"]


def test_token_firmado_con_otro_secreto_no_autentica(api_bd: TestClient) -> None:
    ahora = datetime.now(UTC)
    falsificado = pyjwt.encode(
        {
            "sub": "cualquiera",
            "type": "access",
            "iat": int(ahora.timestamp()),
            "exp": int((ahora + timedelta(minutes=5)).timestamp()),
        },
        "otro-secreto-que-no-es-el-de-la-app",
        algorithm="HS256",
    )

    respuesta = api_bd.get(
        "/api/establecimientos", headers={"Authorization": f"Bearer {falsificado}"}
    )

    assert respuesta.status_code == 401


def test_un_usuario_desactivado_no_puede_iniciar_sesion(api_bd: TestClient) -> None:
    tokens = _login(api_bd)
    administrador = {"Authorization": f"Bearer {tokens['access_token']}"}
    creado = api_bd.post(
        "/api/usuarios",
        json={
            "nombre": "Cuenta Inactiva",
            "correo": "inactiva@liceo.cl",
            "clave": "inactiva123",
        },
        headers=administrador,
    )
    assert creado.status_code == 201, creado.text
    desactivar = api_bd.patch(
        f"/api/usuarios/{creado.json()['id']}",
        json={"activo": False},
        headers=administrador,
    )
    assert desactivar.status_code == 200

    intento = api_bd.post(
        "/api/auth/login",
        json={"correo": "inactiva@liceo.cl", "clave": "inactiva123"},
    )
    desconocido = api_bd.post(
        "/api/auth/login", json={"correo": "nadie@liceo.cl", "clave": "loquesea1"}
    )

    assert intento.status_code == 401
    assert intento.json()["detail"] == desconocido.json()["detail"]


def test_un_usuario_desactivado_pierde_su_sesion_abierta(api_bd: TestClient) -> None:
    tokens = _login(api_bd)
    usuario = api_bd.get(
        "/api/auth/yo",
        headers={"Authorization": f"Bearer {tokens['access_token']}"},
    ).json()
    administrador = {"Authorization": f"Bearer {tokens['access_token']}"}

    desactivar = api_bd.patch(
        f"/api/usuarios/{usuario['id']}", json={"activo": False}, headers=administrador
    )
    assert desactivar.status_code == 200, desactivar.text
    assert desactivar.json()["activo"] is False

    acceso = api_bd.get("/api/establecimientos", headers=administrador)
    assert acceso.status_code == 401

    renovar = api_bd.post(
        "/api/auth/refresh", json={"refresh_token": tokens["refresh_token"]}
    )
    assert renovar.status_code == 401


def test_logout_solo_revoca_la_sesion_indicada(api_bd: TestClient) -> None:
    primera = _login(api_bd)
    segunda = _login(api_bd)

    salida = api_bd.post(
        "/api/auth/logout", json={"refresh_token": primera["refresh_token"]}
    )
    assert salida.status_code == 204

    with UnitOfWork(fabrica_de(api_bd)) as uow:
        revocados = dict(
            uow.requiere_sesion()
            .execute(text("select hash_token, revocado_en from refresh_token"))
            .all()
        )

    assert revocados[hash_refresh_token(str(primera["refresh_token"]))] is not None
    assert revocados[hash_refresh_token(str(segunda["refresh_token"]))] is None

    # La otra sesión sigue sirviendo.
    assert _renovar(api_bd, str(segunda["refresh_token"])) == 200


@pytest.mark.parametrize(
    "refresh",
    ["", "x", "token-inventado-de-mas-de-diez-caracteres"],
)
def test_refresh_invalido_devuelve_401_o_422(
    api_bd: TestClient, refresh: str
) -> None:
    respuesta = api_bd.post("/api/auth/refresh", json={"refresh_token": refresh})

    assert respuesta.status_code in (401, 422)
