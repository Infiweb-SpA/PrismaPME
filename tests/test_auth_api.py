"""Pruebas de sesión: login, bloqueo, rotación, reuso y protección de rutas."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient

from prismapme.infrastructure.db.demo import CLAVE_ADMIN, CORREO_ADMIN
from prismapme.infrastructure.security.tokens import crear_access_token

CREDENCIALES = {"correo": CORREO_ADMIN, "clave": CLAVE_ADMIN}


def _login(cliente: TestClient, **cambios: str) -> dict[str, object]:
    respuesta = cliente.post("/api/auth/login", json={**CREDENCIALES, **cambios})
    assert respuesta.status_code == 200, respuesta.text
    return respuesta.json()


# --- login -----------------------------------------------------------------


def test_login_entrega_tokens_y_usuario(api_bd: TestClient) -> None:
    cuerpo = _login(api_bd)

    assert cuerpo["token_type"] == "bearer"
    assert cuerpo["access_token"]
    assert cuerpo["refresh_token"]
    assert cuerpo["usuario"]["correo"] == CORREO_ADMIN


def test_login_no_revela_si_el_correo_existe(api_bd: TestClient) -> None:
    desconocido = api_bd.post(
        "/api/auth/login", json={"correo": "nadie@liceo.cl", "clave": "loquesea1"}
    )
    clave_mala = api_bd.post(
        "/api/auth/login", json={"correo": CORREO_ADMIN, "clave": "clave-mala"}
    )

    assert desconocido.status_code == 401
    assert clave_mala.status_code == 401
    assert desconocido.json()["detail"] == clave_mala.json()["detail"]


def test_bloqueo_tras_intentos_fallidos(api_bd: TestClient) -> None:
    for _ in range(5):
        fallo = api_bd.post(
            "/api/auth/login", json={"correo": CORREO_ADMIN, "clave": "mala"}
        )
        assert fallo.status_code == 401

    bloqueado = api_bd.post("/api/auth/login", json=CREDENCIALES)
    assert bloqueado.status_code == 429
    assert "minuto" in bloqueado.json()["detail"]

    # Incluso con la clave correcta sigue bloqueado mientras dure la ventana.
    assert api_bd.post("/api/auth/login", json=CREDENCIALES).status_code == 429


def test_un_login_exitoso_reinicia_el_contador(api_bd: TestClient) -> None:
    for _ in range(3):
        api_bd.post("/api/auth/login", json={"correo": CORREO_ADMIN, "clave": "mala"})

    assert api_bd.post("/api/auth/login", json=CREDENCIALES).status_code == 200

    for _ in range(3):
        api_bd.post("/api/auth/login", json={"correo": CORREO_ADMIN, "clave": "mala"})

    # Si el contador no se hubiera reiniciado, aquí ya estaría bloqueado.
    assert api_bd.post("/api/auth/login", json=CREDENCIALES).status_code == 200


# --- refresh ---------------------------------------------------------------


def test_refresh_rota_el_token(api_bd: TestClient) -> None:
    original = _login(api_bd)

    respuesta = api_bd.post(
        "/api/auth/refresh", json={"refresh_token": original["refresh_token"]}
    )

    assert respuesta.status_code == 200
    nuevo = respuesta.json()
    assert nuevo["refresh_token"] != original["refresh_token"]
    assert nuevo["access_token"] != original["access_token"]


def test_reusar_un_refresh_rotado_revoca_todas_las_sesiones(api_bd: TestClient) -> None:
    original = _login(api_bd)
    nuevo = api_bd.post(
        "/api/auth/refresh", json={"refresh_token": original["refresh_token"]}
    ).json()

    reuso = api_bd.post(
        "/api/auth/refresh", json={"refresh_token": original["refresh_token"]}
    )
    assert reuso.status_code == 401
    assert "revocada" in reuso.json()["detail"]

    # El token que era válido también quedó revocado.
    posterior = api_bd.post(
        "/api/auth/refresh", json={"refresh_token": nuevo["refresh_token"]}
    )
    assert posterior.status_code == 401


def test_refresh_inexistente_devuelve_401(api_bd: TestClient) -> None:
    respuesta = api_bd.post(
        "/api/auth/refresh", json={"refresh_token": "token-que-no-existe"}
    )

    assert respuesta.status_code == 401


# --- logout ----------------------------------------------------------------


def test_logout_revoca_el_refresh(api_bd: TestClient) -> None:
    tokens = _login(api_bd)

    salida = api_bd.post(
        "/api/auth/logout", json={"refresh_token": tokens["refresh_token"]}
    )
    assert salida.status_code == 204

    posterior = api_bd.post(
        "/api/auth/refresh", json={"refresh_token": tokens["refresh_token"]}
    )
    assert posterior.status_code == 401


def test_logout_es_idempotente(api_bd: TestClient) -> None:
    tokens = _login(api_bd)

    primero = api_bd.post(
        "/api/auth/logout", json={"refresh_token": tokens["refresh_token"]}
    )
    segundo = api_bd.post(
        "/api/auth/logout", json={"refresh_token": tokens["refresh_token"]}
    )

    assert primero.status_code == 204
    assert segundo.status_code == 204


# --- protección de rutas ---------------------------------------------------


def test_ruta_protegida_sin_token_devuelve_401(api_bd: TestClient) -> None:
    respuesta = api_bd.get("/api/establecimientos")

    assert respuesta.status_code == 401
    assert respuesta.json()["title"] == "No autenticado"
    assert respuesta.headers["content-type"].startswith("application/problem+json")


def test_ruta_protegida_con_token_invalido_devuelve_401(api_bd: TestClient) -> None:
    respuesta = api_bd.get(
        "/api/establecimientos", headers={"Authorization": "Bearer no-es-un-jwt"}
    )

    assert respuesta.status_code == 401


def test_token_expirado_devuelve_401(api_bd: TestClient) -> None:
    ayer = datetime.now(UTC) - timedelta(days=1)
    vencido, _ = crear_access_token(
        "cualquier-id", secreto="desarrollo-cambiar-antes-de-produccion", minutos=1, ahora=ayer
    )

    respuesta = api_bd.get(
        "/api/establecimientos", headers={"Authorization": f"Bearer {vencido}"}
    )

    assert respuesta.status_code == 401
    assert "expiró" in respuesta.json()["detail"]


def test_yo_devuelve_el_usuario_de_la_sesion(api_bd: TestClient) -> None:
    tokens = _login(api_bd)

    respuesta = api_bd.get(
        "/api/auth/yo", headers={"Authorization": f"Bearer {tokens['access_token']}"}
    )

    assert respuesta.status_code == 200
    assert respuesta.json()["correo"] == CORREO_ADMIN


def test_ruta_protegida_con_token_valido_funciona(api_bd: TestClient) -> None:
    tokens = _login(api_bd)

    respuesta = api_bd.get(
        "/api/establecimientos",
        headers={"Authorization": f"Bearer {tokens['access_token']}"},
    )

    assert respuesta.status_code == 200


@pytest.mark.parametrize("cabecera", ["Bearer", "Bearer ", "Basic abc"])
def test_cabeceras_mal_formadas_devuelven_401(
    api_bd: TestClient, cabecera: str
) -> None:
    respuesta = api_bd.get("/api/establecimientos", headers={"Authorization": cabecera})

    assert respuesta.status_code in (401, 403)
