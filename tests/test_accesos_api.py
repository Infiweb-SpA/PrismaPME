"""Pruebas de accesos públicos: enlaces reutilizables con token temporal (F1.6)."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

from conftest import cabecera_de, crear_usuario_en_bd, fabrica_de
from fastapi.testclient import TestClient
from sqlalchemy import text

from prismapme.domain.nucleo.rut import calcular_dv
from prismapme.infrastructure.db.unit_of_work import UnitOfWork

RUT_VALIDO = "12345678-5"


def _rut(numero: int) -> str:
    cuerpo = f"{numero:08d}"
    return f"{cuerpo}-{calcular_dv(cuerpo)}"


def _preparar(cliente: TestClient) -> tuple[str, str]:
    """Establecimiento con año activo, listo para crear accesos."""
    establecimiento = cliente.post(
        "/api/establecimientos", json={"nombre": "Liceo Salidas"}
    ).json()["id"]
    anio = cliente.post(
        f"/api/establecimientos/{establecimiento}/anios", json={"nombre": "2026"}
    ).json()["id"]
    activar = cliente.post(
        f"/api/establecimientos/{establecimiento}/anios/{anio}/activar"
    )
    assert activar.status_code == 200, activar.text
    return establecimiento, anio


def _crear_acceso(
    cliente: TestClient, establecimiento: str, **cambios: object
) -> dict:
    datos = {"tipo": "SALIDA", "titulo": "Salida al museo", **cambios}
    respuesta = cliente.post(
        f"/api/establecimientos/{establecimiento}/accesos", json=datos
    )
    assert respuesta.status_code == 201, respuesta.text
    return respuesta.json()


# --- creación y listado ----------------------------------------------------


def test_crear_acceso_devuelve_el_token_una_sola_vez(cliente_bd: TestClient) -> None:
    establecimiento, _ = _preparar(cliente_bd)

    creado = _crear_acceso(cliente_bd, establecimiento, minutos_vigencia=45)

    assert creado["token"]
    assert creado["tipo"] == "SALIDA"
    assert creado["cerrada_en"] is None

    # El token en claro no queda en la base: solo su hash.
    with UnitOfWork(fabrica_de(cliente_bd)) as uow:
        guardado = uow.requiere_sesion().execute(
            text("select token_hash from sesion_publica where id = :id"),
            {"id": creado["id"]},
        ).scalar_one()
    assert guardado != creado["token"]

    # Y el listado no lo vuelve a exponer.
    listado = cliente_bd.get(f"/api/establecimientos/{establecimiento}/accesos")
    assert listado.status_code == 200
    assert "token" not in listado.json()[0]


def test_crear_acceso_exige_anio_activo(cliente_bd: TestClient) -> None:
    establecimiento = cliente_bd.post(
        "/api/establecimientos", json={"nombre": "Sin Año"}
    ).json()["id"]

    respuesta = cliente_bd.post(
        f"/api/establecimientos/{establecimiento}/accesos",
        json={"tipo": "REUNION", "titulo": "Reunión de apoderados"},
    )

    assert respuesta.status_code == 409
    assert "año escolar activo" in respuesta.json()["detail"]


def test_vigencia_fuera_de_rango_devuelve_422(cliente_bd: TestClient) -> None:
    establecimiento, _ = _preparar(cliente_bd)

    respuesta = cliente_bd.post(
        f"/api/establecimientos/{establecimiento}/accesos",
        json={"tipo": "SALIDA", "titulo": "Salida", "minutos_vigencia": 9999},
    )

    assert respuesta.status_code == 422


def test_titulo_corto_devuelve_422(cliente_bd: TestClient) -> None:
    establecimiento, _ = _preparar(cliente_bd)

    respuesta = cliente_bd.post(
        f"/api/establecimientos/{establecimiento}/accesos",
        json={"tipo": "SALIDA", "titulo": "ab"},
    )

    assert respuesta.status_code == 422


def test_aislamiento_entre_establecimientos(cliente_bd: TestClient) -> None:
    a, _ = _preparar(cliente_bd)
    b, _ = _preparar(cliente_bd)
    usuario = crear_usuario_en_bd(
        cliente_bd, nombre="Docente", correo="doc@liceo.cl", clave="docente123"
    )
    cliente_bd.post(
        f"/api/establecimientos/{a}/usuarios/{usuario}/roles",
        json={"rol": "DOCENTE"},
    )
    cabecera = cabecera_de(cliente_bd, "doc@liceo.cl", "docente123")

    # Puede crear en A…
    assert (
        cliente_bd.post(
            f"/api/establecimientos/{a}/accesos",
            json={"tipo": "SALIDA", "titulo": "Salida A"},
            headers=cabecera,
        ).status_code
        == 201
    )

    # …y no en B, donde no tiene rol.
    assert (
        cliente_bd.post(
            f"/api/establecimientos/{b}/accesos",
            json={"tipo": "SALIDA", "titulo": "Salida B"},
            headers=cabecera,
        ).status_code
        == 403
    )


# --- lado público ----------------------------------------------------------


def test_el_enlace_publico_muestra_la_actividad(cliente_bd: TestClient) -> None:
    establecimiento, _ = _preparar(cliente_bd)
    creado = _crear_acceso(cliente_bd, establecimiento)

    respuesta = cliente_bd.get(f"/api/publico/{creado['token']}")

    assert respuesta.status_code == 200
    cuerpo = respuesta.json()
    assert cuerpo["titulo"] == "Salida al museo"
    assert cuerpo["tipo"] == "SALIDA"
    assert cuerpo["establecimiento"] == "Liceo Salidas"


def test_token_inexistente_devuelve_404(cliente_bd: TestClient) -> None:
    assert cliente_bd.get("/api/publico/token-inventado").status_code == 404


def test_registrar_firma(cliente_bd: TestClient) -> None:
    establecimiento, _ = _preparar(cliente_bd)
    creado = _crear_acceso(cliente_bd, establecimiento)

    respuesta = cliente_bd.post(
        f"/api/publico/{creado['token']}/registros",
        json={"run": RUT_VALIDO, "nombre": "Ana Pérez"},
    )

    assert respuesta.status_code == 201, respuesta.text
    assert respuesta.json()["run"] == "12345678-5"

    registros = cliente_bd.get(
        f"/api/establecimientos/{establecimiento}/accesos/{creado['id']}/registros"
    ).json()
    assert len(registros) == 1
    assert registros[0]["nombre"] == "Ana Pérez"


def test_el_enlace_es_reutilizable(cliente_bd: TestClient) -> None:
    establecimiento, _ = _preparar(cliente_bd)
    creado = _crear_acceso(cliente_bd, establecimiento)

    for numero in range(20_000_000, 20_000_005):
        respuesta = cliente_bd.post(
            f"/api/publico/{creado['token']}/registros",
            json={"run": _rut(numero), "nombre": f"Alumno {numero}"},
        )
        assert respuesta.status_code == 201, respuesta.text

    registros = cliente_bd.get(
        f"/api/establecimientos/{establecimiento}/accesos/{creado['id']}/registros"
    ).json()
    assert len(registros) == 5


def test_run_repetido_devuelve_409(cliente_bd: TestClient) -> None:
    establecimiento, _ = _preparar(cliente_bd)
    creado = _crear_acceso(cliente_bd, establecimiento)
    datos = {"run": RUT_VALIDO, "nombre": "Ana Pérez"}

    assert (
        cliente_bd.post(
            f"/api/publico/{creado['token']}/registros", json=datos
        ).status_code
        == 201
    )
    segunda = cliente_bd.post(
        f"/api/publico/{creado['token']}/registros", json=datos
    )

    assert segunda.status_code == 409


def test_run_invalido_devuelve_422(cliente_bd: TestClient) -> None:
    establecimiento, _ = _preparar(cliente_bd)
    creado = _crear_acceso(cliente_bd, establecimiento)

    respuesta = cliente_bd.post(
        f"/api/publico/{creado['token']}/registros",
        json={"run": "12.345.678-9", "nombre": "Ana Pérez"},
    )

    assert respuesta.status_code == 422


def test_enlace_cerrado_no_acepta_registros(cliente_bd: TestClient) -> None:
    establecimiento, _ = _preparar(cliente_bd)
    creado = _crear_acceso(cliente_bd, establecimiento)

    cerrar = cliente_bd.post(
        f"/api/establecimientos/{establecimiento}/accesos/{creado['id']}/cerrar"
    )
    assert cerrar.status_code == 200
    assert cerrar.json()["cerrada_en"] is not None

    assert cliente_bd.get(f"/api/publico/{creado['token']}").status_code == 409
    assert (
        cliente_bd.post(
            f"/api/publico/{creado['token']}/registros",
            json={"run": RUT_VALIDO, "nombre": "Ana Pérez"},
        ).status_code
        == 409
    )


def test_enlace_vencido_no_sirve(cliente_bd: TestClient) -> None:
    establecimiento, _ = _preparar(cliente_bd)
    creado = _crear_acceso(cliente_bd, establecimiento)

    with UnitOfWork(fabrica_de(cliente_bd)) as uow:
        uow.requiere_sesion().execute(
            text("update sesion_publica set expira_en = :pasado where id = :id"),
            {
                "pasado": (datetime.now(UTC) - timedelta(minutes=1)).strftime(
                    "%Y-%m-%d %H:%M:%S.%f"
                ),
                "id": creado["id"],
            },
        )

    respuesta = cliente_bd.get(f"/api/publico/{creado['token']}")

    assert respuesta.status_code == 409
    assert "expiró" in respuesta.json()["detail"]


def test_crear_y_cerrar_quedan_auditados(cliente_bd: TestClient) -> None:
    establecimiento, _ = _preparar(cliente_bd)
    creado = _crear_acceso(cliente_bd, establecimiento)
    cliente_bd.post(
        f"/api/establecimientos/{establecimiento}/accesos/{creado['id']}/cerrar"
    )

    acciones = {
        fila["accion"]
        for fila in cliente_bd.get(
            "/api/auditoria", params={"establecimiento_id": establecimiento}
        ).json()
    }

    assert {"acceso.creado", "acceso.cerrado"} <= acciones
