"""Endurecimiento HTTP: límite de login y cabeceras de seguridad (F1.8)."""

from __future__ import annotations

from fastapi.testclient import TestClient

from prismapme.infrastructure.db.demo import CLAVE_ADMIN, CORREO_ADMIN


def test_el_login_limita_intentos_por_ip(api_bd: TestClient) -> None:
    # Correos distintos: el bloqueo por cuenta no interviene, solo el límite por IP.
    for numero in range(20):
        intento = api_bd.post(
            "/api/auth/login",
            json={"correo": f"intento{numero}@liceo.cl", "clave": "loquesea1"},
        )
        assert intento.status_code == 401, intento.text

    bloqueado = api_bd.post(
        "/api/auth/login", json={"correo": CORREO_ADMIN, "clave": CLAVE_ADMIN}
    )

    assert bloqueado.status_code == 429
    assert "intentos de inicio de sesión" in bloqueado.json()["detail"]


def test_las_respuestas_traen_cabeceras_de_seguridad(api_bd: TestClient) -> None:
    respuesta = api_bd.get("/health")

    assert respuesta.status_code == 200
    assert respuesta.headers["x-content-type-options"] == "nosniff"
    assert respuesta.headers["x-frame-options"] == "DENY"
    assert respuesta.headers["referrer-policy"] == "no-referrer"
    assert "default-src 'none'" in respuesta.headers["content-security-policy"]


def test_las_cabeceras_tambien_van_en_errores(api_bd: TestClient) -> None:
    respuesta = api_bd.get("/api/establecimientos")

    assert respuesta.status_code == 401
    assert respuesta.headers["x-content-type-options"] == "nosniff"
    assert respuesta.headers["x-frame-options"] == "DENY"
