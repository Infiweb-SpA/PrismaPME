"""Revocación inmediata de access tokens (F1.8, mejora de seguridad).

El JWT es corto pero no se puede retirar por sí solo. Con la denylist por `jti`
y la marca `sesiones_revocadas_en` el logout, el reuso de refresh y la
desactivación cortan el acceso en el acto, no en 15 minutos.
"""

from __future__ import annotations

from fastapi.testclient import TestClient

from prismapme.infrastructure.db.demo import CLAVE_ADMIN, CORREO_ADMIN

CREDENCIALES = {"correo": CORREO_ADMIN, "clave": CLAVE_ADMIN}


def _login(cliente: TestClient, correo: str = CORREO_ADMIN, clave: str = CLAVE_ADMIN) -> dict:
    respuesta = cliente.post(
        "/api/auth/login", json={"correo": correo, "clave": clave}
    )
    assert respuesta.status_code == 200, respuesta.text
    return respuesta.json()


def _con(tokens: dict) -> dict[str, str]:
    return {"Authorization": f"Bearer {tokens['access_token']}"}


def test_logout_revoca_el_access_al_instante(api_bd: TestClient) -> None:
    tokens = _login(api_bd)
    assert api_bd.get("/api/establecimientos", headers=_con(tokens)).status_code == 200

    salida = api_bd.post(
        "/api/auth/logout",
        json={"refresh_token": tokens["refresh_token"]},
        headers=_con(tokens),
    )
    assert salida.status_code == 204

    assert api_bd.get("/api/establecimientos", headers=_con(tokens)).status_code == 401


def test_logout_no_revoca_la_otra_sesion(api_bd: TestClient) -> None:
    primera = _login(api_bd)
    segunda = _login(api_bd)

    api_bd.post(
        "/api/auth/logout",
        json={"refresh_token": primera["refresh_token"]},
        headers=_con(primera),
    )

    assert api_bd.get("/api/establecimientos", headers=_con(primera)).status_code == 401
    assert api_bd.get("/api/establecimientos", headers=_con(segunda)).status_code == 200


def test_el_reuso_de_refresh_revoca_todos_los_access(api_bd: TestClient) -> None:
    original = _login(api_bd)
    renovado = api_bd.post(
        "/api/auth/refresh", json={"refresh_token": original["refresh_token"]}
    ).json()

    # Ambos access siguen vivos hasta que se detecta el reuso.
    assert api_bd.get("/api/establecimientos", headers=_con(original)).status_code == 200
    assert api_bd.get("/api/establecimientos", headers=_con(renovado)).status_code == 200

    reuso = api_bd.post(
        "/api/auth/refresh", json={"refresh_token": original["refresh_token"]}
    )
    assert reuso.status_code == 401

    assert api_bd.get("/api/establecimientos", headers=_con(original)).status_code == 401
    assert api_bd.get("/api/establecimientos", headers=_con(renovado)).status_code == 401

    # Un login posterior vuelve a funcionar: la marca no bloquea tokens nuevos.
    nuevo = _login(api_bd)
    assert api_bd.get("/api/establecimientos", headers=_con(nuevo)).status_code == 200


def test_reactivar_una_cuenta_no_resucita_los_access_anteriores(
    api_bd: TestClient,
) -> None:
    administrador = _login(api_bd)
    admin = _con(administrador)
    creado = api_bd.post(
        "/api/usuarios",
        json={
            "nombre": "Cuenta Temporal",
            "correo": "temporal@liceo.cl",
            "clave": "temporal123",
        },
        headers=admin,
    )
    assert creado.status_code == 201, creado.text

    usuario = _login(api_bd, "temporal@liceo.cl", "temporal123")
    # Autenticado, pero sin rol: 403 (no 401).
    assert api_bd.get("/api/establecimientos", headers=_con(usuario)).status_code == 403

    for activo in (False, True):
        cambio = api_bd.patch(
            f"/api/usuarios/{creado.json()['id']}",
            json={"activo": activo},
            headers=admin,
        )
        assert cambio.status_code == 200, cambio.text

    # Aunque la cuenta volvió a estar activa, el access emitido antes no sirve.
    assert api_bd.get("/api/establecimientos", headers=_con(usuario)).status_code == 401

    de_nuevo = _login(api_bd, "temporal@liceo.cl", "temporal123")
    assert (
        api_bd.get("/api/establecimientos", headers=_con(de_nuevo)).status_code == 403
    )


def test_el_refresh_por_cookie_renueva_sin_cuerpo(api_bd: TestClient) -> None:
    tokens = _login(api_bd)
    cookie = api_bd.cookies.get("prismapme_refresh")
    assert cookie == tokens["refresh_token"]

    respuesta = api_bd.post("/api/auth/refresh", json={})

    assert respuesta.status_code == 200, respuesta.text
    nuevo = respuesta.json()
    assert nuevo["access_token"] != tokens["access_token"]
    assert api_bd.cookies.get("prismapme_refresh") == nuevo["refresh_token"]


def test_la_cookie_del_refresh_es_httponly_y_lax(api_bd: TestClient) -> None:
    respuesta = api_bd.post("/api/auth/login", json=CREDENCIALES)

    cookie = respuesta.headers.get("set-cookie", "").lower()
    assert "prismapme_refresh=" in cookie
    assert "httponly" in cookie
    assert "samesite=lax" in cookie
    assert "path=/api/auth" in cookie
