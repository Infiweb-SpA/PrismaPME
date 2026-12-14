"""E2E de los tres flujos públicos (F1.8).

Salida pedagógica, reunión de plan local y entrevista con apoderado comparten el
mismo mecanismo de enlace (ADR-011) y la misma evidencia (ADR-012). Esta prueba
recorre el flujo completo de cada tipo sobre la API real: crear, consultar,
firmar, verificar el comprobante, impedir el RUN repetido y cerrar.
"""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from prismapme.domain.nucleo.rut import calcular_dv

AGENTE = "Mozilla/5.0 (Linux; Android 14) Flujo-Publico"


def _rut(numero: int) -> str:
    cuerpo = f"{numero:08d}"
    return f"{cuerpo}-{calcular_dv(cuerpo)}"


def _preparar(cliente: TestClient, nombre: str) -> str:
    establecimiento = cliente.post(
        "/api/establecimientos", json={"nombre": nombre}
    ).json()["id"]
    anio = cliente.post(
        f"/api/establecimientos/{establecimiento}/anios", json={"nombre": "2026"}
    ).json()["id"]
    activar = cliente.post(
        f"/api/establecimientos/{establecimiento}/anios/{anio}/activar"
    )
    assert activar.status_code == 200, activar.text
    return str(establecimiento)


def _crear_acceso(
    cliente: TestClient, establecimiento: str, tipo: str, titulo: str
) -> dict:
    respuesta = cliente.post(
        f"/api/establecimientos/{establecimiento}/accesos",
        json={"tipo": tipo, "titulo": titulo},
    )
    assert respuesta.status_code == 201, respuesta.text
    return respuesta.json()


def _firmar(cliente: TestClient, token: str, run: str, nombre: str) -> int:
    respuesta = cliente.post(
        f"/api/publico/{token}/registros",
        json={"run": run, "nombre": nombre},
        headers={"User-Agent": AGENTE},
    )
    return respuesta.status_code


@pytest.mark.parametrize(
    ("tipo", "titulo", "firmantes"),
    [
        ("SALIDA", "Salida al Museo de Historia Natural", ["Ana Pérez", "Bruno Soto"]),
        ("REUNION", "Reunión del plan local de convivencia", ["Carla Díaz"]),
        ("ENTREVISTA", "Entrevista de apoderado de 2° medio", ["Diego Rojas"]),
    ],
    ids=["salida", "reunion", "entrevista"],
)
def test_flujo_publico_completo(
    cliente_bd: TestClient, tipo: str, titulo: str, firmantes: list[str]
) -> None:
    establecimiento = _preparar(cliente_bd, f"Liceo {tipo.title()}")
    acceso = _crear_acceso(cliente_bd, establecimiento, tipo, titulo)

    actividad = cliente_bd.get(f"/api/publico/{acceso['token']}")
    assert actividad.status_code == 200, actividad.text
    assert actividad.json()["tipo"] == tipo
    assert actividad.json()["titulo"] == titulo
    assert actividad.json()["alcance_firma"]

    # Cada firmante recibe su comprobante.
    comprobantes = []
    for indice, nombre in enumerate(firmantes):
        run = _rut(21_000_000 + indice)
        firma = cliente_bd.post(
            f"/api/publico/{acceso['token']}/registros",
            json={"run": run, "nombre": nombre},
            headers={"User-Agent": AGENTE},
        )
        assert firma.status_code == 201, firma.text
        comprobantes.append(firma.json()["evidencia"])

    # Un RUN no puede firmar dos veces la misma actividad.
    assert _firmar(cliente_bd, acceso["token"], _rut(21_000_000), "Ana Pérez") == 409

    registros = cliente_bd.get(
        f"/api/establecimientos/{establecimiento}/accesos/{acceso['id']}/registros"
    ).json()
    assert len(registros) == len(firmantes)
    assert all(registro["evidencia"]["integra"] for registro in registros)

    for comprobante in comprobantes:
        verificacion = cliente_bd.get(
            f"/api/publico/evidencias/{comprobante['id']}"
        )
        assert verificacion.status_code == 200, verificacion.text
        assert verificacion.json()["integra"] is True
        assert verificacion.json()["metodo"] == "ENLACE"
        assert verificacion.json()["tipo"] == tipo

    # El responsable cierra la actividad: deja de aceptar firmas.
    cierre = cliente_bd.post(
        f"/api/establecimientos/{establecimiento}/accesos/{acceso['id']}/cerrar"
    )
    assert cierre.status_code == 200, cierre.text
    assert cierre.json()["cerrada_en"] is not None

    assert cliente_bd.get(f"/api/publico/{acceso['token']}").status_code == 409
    assert (
        _firmar(cliente_bd, acceso["token"], _rut(21_000_099), "Tarde Llega") == 409
    )

    # Cerrar no borra registros ni evidencias.
    posteriores = cliente_bd.get(
        f"/api/establecimientos/{establecimiento}/accesos/{acceso['id']}/registros"
    ).json()
    assert len(posteriores) == len(firmantes)
    assert all(registro["evidencia"]["integra"] for registro in posteriores)


@pytest.mark.parametrize("tipo", ["SALIDA", "REUNION", "ENTREVISTA"])
def test_el_enlace_solo_sirve_para_su_actividad(
    cliente_bd: TestClient, tipo: str
) -> None:
    establecimiento = _preparar(cliente_bd, f"Liceo {tipo.title()} 2")
    acceso = _crear_acceso(cliente_bd, establecimiento, tipo, f"Actividad {tipo}")

    actividad = cliente_bd.get(f"/api/publico/{acceso['token']}").json()
    assert actividad["tipo"] == tipo

    # Un token inventado no resuelve ninguna actividad.
    assert cliente_bd.get("/api/publico/no-es-un-token").status_code == 404
