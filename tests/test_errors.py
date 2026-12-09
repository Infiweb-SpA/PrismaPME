"""Pruebas del contrato de errores: Problem Details y no filtración de internos."""

from __future__ import annotations

from fastapi import FastAPI
from fastapi.testclient import TestClient


def test_ruta_inexistente_devuelve_problem_json(client: TestClient) -> None:
    respuesta = client.get("/no-existe")

    assert respuesta.status_code == 404
    assert respuesta.headers["content-type"].startswith("application/problem+json")

    cuerpo = respuesta.json()
    assert cuerpo["status"] == 404
    assert cuerpo["title"] == "No encontrado"
    assert cuerpo["instance"] == "/no-existe"
    assert cuerpo["request_id"] == respuesta.headers["X-Request-ID"]


def test_metodo_no_permitido_devuelve_405(client: TestClient) -> None:
    respuesta = client.post("/health")

    assert respuesta.status_code == 405
    assert respuesta.json()["title"] == "Método no permitido"


def test_error_de_validacion_lista_los_campos(client: TestClient) -> None:
    app: FastAPI = client.app

    @app.get("/api/_prueba-validacion")
    def _prueba(numero: int) -> dict[str, int]:
        return {"numero": numero}

    respuesta = client.get("/api/_prueba-validacion", params={"numero": "no-es-numero"})

    assert respuesta.status_code == 422
    cuerpo = respuesta.json()
    assert cuerpo["status"] == 422
    assert cuerpo["errors"]
    assert cuerpo["errors"][0]["campo"] == "query.numero"


def test_error_500_no_filtra_detalle_ni_traza(client: TestClient) -> None:
    app: FastAPI = client.app

    @app.get("/api/_prueba-error")
    def _prueba() -> None:
        raise RuntimeError("secreto interno que no debe salir")

    respuesta = client.get("/api/_prueba-error")

    assert respuesta.status_code == 500
    assert "secreto interno" not in respuesta.text
    assert "Traceback" not in respuesta.text
    assert respuesta.json()["title"] == "Error interno"
    assert respuesta.json()["request_id"] == respuesta.headers["X-Request-ID"]
