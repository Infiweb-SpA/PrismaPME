"""Pruebas de los endpoints de establecimientos y año escolar (F1.1)."""

from __future__ import annotations

from fastapi.testclient import TestClient

ESTABLECIMIENTO = {"nombre": "Liceo Bicentenario", "rut": "76.543.210-3"}


def _crear_establecimiento(cliente: TestClient, **extra: str) -> dict[str, object]:
    respuesta = cliente.post("/api/establecimientos", json={**ESTABLECIMIENTO, **extra})
    assert respuesta.status_code == 201, respuesta.text
    return respuesta.json()


def _crear_anio(
    cliente: TestClient, establecimiento_id: str, nombre: str = "2026"
) -> dict[str, object]:
    respuesta = cliente.post(
        f"/api/establecimientos/{establecimiento_id}/anios",
        json={"nombre": nombre, "fecha_inicio": "2026-03-01", "fecha_fin": "2026-12-31"},
    )
    assert respuesta.status_code == 201, respuesta.text
    return respuesta.json()


# --- establecimientos ------------------------------------------------------


def test_crear_y_listar_establecimientos(cliente_bd: TestClient) -> None:
    creado = _crear_establecimiento(cliente_bd)

    assert creado["nombre"] == "Liceo Bicentenario"
    assert creado["rut"] == "76543210-3"
    assert creado["activo"] is True

    listado = cliente_bd.get("/api/establecimientos")
    assert listado.status_code == 200
    assert [fila["id"] for fila in listado.json()] == [creado["id"]]


def test_rut_invalido_devuelve_422(cliente_bd: TestClient) -> None:
    respuesta = cliente_bd.post(
        "/api/establecimientos", json={"nombre": "Liceo", "rut": "76.543.210-8"}
    )

    assert respuesta.status_code == 422
    assert "RUT" in respuesta.json()["detail"]


def test_nombre_corto_devuelve_422(cliente_bd: TestClient) -> None:
    respuesta = cliente_bd.post("/api/establecimientos", json={"nombre": "L"})

    assert respuesta.status_code == 422
    assert respuesta.json()["errors"][0]["campo"] == "body.nombre"


def test_rut_duplicado_devuelve_409(cliente_bd: TestClient) -> None:
    _crear_establecimiento(cliente_bd)

    respuesta = cliente_bd.post("/api/establecimientos", json=ESTABLECIMIENTO)

    assert respuesta.status_code == 409
    assert "RUT" in respuesta.json()["detail"]


def test_establecimiento_inexistente_devuelve_404(cliente_bd: TestClient) -> None:
    respuesta = cliente_bd.get("/api/establecimientos/no-existe")

    assert respuesta.status_code == 404
    assert respuesta.json()["title"] == "No encontrado"


# --- año escolar -----------------------------------------------------------


def test_crear_anio_nace_en_planificacion(cliente_bd: TestClient) -> None:
    establecimiento = _crear_establecimiento(cliente_bd)

    anio = _crear_anio(cliente_bd, str(establecimiento["id"]))

    assert anio["estado"] == "PLANIFICACION"
    assert anio["fecha_inicio"] == "2026-03-01"


def test_anio_duplicado_devuelve_409(cliente_bd: TestClient) -> None:
    establecimiento = _crear_establecimiento(cliente_bd)
    _crear_anio(cliente_bd, str(establecimiento["id"]))

    respuesta = cliente_bd.post(
        f"/api/establecimientos/{establecimiento['id']}/anios",
        json={"nombre": "2026"},
    )

    assert respuesta.status_code == 409


def test_fechas_invertidas_devuelven_422(cliente_bd: TestClient) -> None:
    establecimiento = _crear_establecimiento(cliente_bd)

    respuesta = cliente_bd.post(
        f"/api/establecimientos/{establecimiento['id']}/anios",
        json={"nombre": "2026", "fecha_inicio": "2026-12-01", "fecha_fin": "2026-03-01"},
    )

    assert respuesta.status_code == 422
    assert "anterior" in respuesta.json()["detail"]


def test_activar_y_cerrar_anio(cliente_bd: TestClient) -> None:
    establecimiento = _crear_establecimiento(cliente_bd)
    anio = _crear_anio(cliente_bd, str(establecimiento["id"]))
    base = f"/api/establecimientos/{establecimiento['id']}/anios/{anio['id']}"

    activado = cliente_bd.post(f"{base}/activar")
    assert activado.status_code == 200
    assert activado.json()["estado"] == "ACTIVO"

    cerrado = cliente_bd.post(f"{base}/cerrar")
    assert cerrado.status_code == 200
    assert cerrado.json()["estado"] == "CERRADO"


def test_solo_un_anio_activo_por_establecimiento(cliente_bd: TestClient) -> None:
    establecimiento = _crear_establecimiento(cliente_bd)
    primero = _crear_anio(cliente_bd, str(establecimiento["id"]), "2026")
    segundo = _crear_anio(cliente_bd, str(establecimiento["id"]), "2027")
    base = f"/api/establecimientos/{establecimiento['id']}/anios"

    assert cliente_bd.post(f"{base}/{primero['id']}/activar").status_code == 200

    respuesta = cliente_bd.post(f"{base}/{segundo['id']}/activar")

    assert respuesta.status_code == 409
    assert "2026" in respuesta.json()["detail"]


def test_anio_cerrado_no_se_puede_reactivar_ni_editar(cliente_bd: TestClient) -> None:
    establecimiento = _crear_establecimiento(cliente_bd)
    anio = _crear_anio(cliente_bd, str(establecimiento["id"]))
    base = f"/api/establecimientos/{establecimiento['id']}/anios/{anio['id']}"

    cliente_bd.post(f"{base}/activar")
    cliente_bd.post(f"{base}/cerrar")

    reactivar = cliente_bd.post(f"{base}/activar")
    assert reactivar.status_code == 409

    editar = cliente_bd.patch(base, json={"nombre": "2027"})
    assert editar.status_code == 409
    assert "solo lectura" in editar.json()["detail"]


def test_editar_anio_en_planificacion(cliente_bd: TestClient) -> None:
    establecimiento = _crear_establecimiento(cliente_bd)
    anio = _crear_anio(cliente_bd, str(establecimiento["id"]))
    base = f"/api/establecimientos/{establecimiento['id']}/anios/{anio['id']}"

    respuesta = cliente_bd.patch(base, json={"nombre": "2026-A"})

    assert respuesta.status_code == 200
    assert respuesta.json()["nombre"] == "2026-A"


def test_anio_de_otro_establecimiento_devuelve_404(cliente_bd: TestClient) -> None:
    primero = _crear_establecimiento(cliente_bd, nombre="Liceo A", rut="76.543.210-3")
    segundo = _crear_establecimiento(cliente_bd, nombre="Liceo B", rut="12.345.678-5")
    anio = _crear_anio(cliente_bd, str(primero["id"]))

    respuesta = cliente_bd.get(
        f"/api/establecimientos/{segundo['id']}/anios/{anio['id']}"
    )

    # La ruta de detalle no existe: se comprueba que no aparece en el listado.
    listado = cliente_bd.get(f"/api/establecimientos/{segundo['id']}/anios")
    assert listado.status_code == 200
    assert listado.json() == []

    activar = cliente_bd.post(
        f"/api/establecimientos/{segundo['id']}/anios/{anio['id']}/activar"
    )
    assert activar.status_code == 404
    assert respuesta.status_code in (404, 405)


def test_listar_anios_incluye_los_del_establecimiento(cliente_bd: TestClient) -> None:
    establecimiento = _crear_establecimiento(cliente_bd)
    _crear_anio(cliente_bd, str(establecimiento["id"]), "2026")
    _crear_anio(cliente_bd, str(establecimiento["id"]), "2027")

    respuesta = cliente_bd.get(f"/api/establecimientos/{establecimiento['id']}/anios")

    assert respuesta.status_code == 200
    assert {anio["nombre"] for anio in respuesta.json()} == {"2026", "2027"}
