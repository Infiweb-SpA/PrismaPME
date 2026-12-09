"""Pruebas de los endpoints de sistema y del identificador de petición."""

from __future__ import annotations

from fastapi.testclient import TestClient


def test_health_responde_ok(client: TestClient) -> None:
    respuesta = client.get("/health")

    assert respuesta.status_code == 200
    cuerpo = respuesta.json()
    assert cuerpo["status"] == "ok"
    assert cuerpo["app"] == "PrismaPME"
    assert cuerpo["environment"] == "local"


def test_version_expone_la_version(client: TestClient) -> None:
    respuesta = client.get("/version")

    assert respuesta.status_code == 200
    assert respuesta.json() == {
        "name": "PrismaPME",
        "version": "0.1.0",
        "environment": "local",
    }


def test_health_no_requiere_prefijo_de_api(client: TestClient) -> None:
    """El monitoreo no debe depender del prefijo de negocio."""
    assert client.get("/api/health").status_code == 404


def test_devuelve_identificador_de_peticion(client: TestClient) -> None:
    respuesta = client.get("/health")

    assert respuesta.headers["X-Request-ID"]


def test_respeta_identificador_enviado_por_el_cliente(client: TestClient) -> None:
    respuesta = client.get("/health", headers={"X-Request-ID": "abc-123"})

    assert respuesta.headers["X-Request-ID"] == "abc-123"


def test_identificador_distinto_por_peticion(client: TestClient) -> None:
    primero = client.get("/health").headers["X-Request-ID"]
    segundo = client.get("/health").headers["X-Request-ID"]

    assert primero != segundo
