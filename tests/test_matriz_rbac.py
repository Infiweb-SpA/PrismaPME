"""Matriz RBAC parametrizada (F1.8).

Una prueba por rol contra los endpoints reales que exigen cada permiso. La
expectativa se deriva del catálogo (`MATRIZ_PERMISOS`): si alguien cambia una
ruta o la matriz y no coinciden, estas pruebas fallan.
"""

from __future__ import annotations

from typing import Any

import pytest
from conftest import cabecera_de, crear_usuario_en_bd, fabrica_de
from fastapi.testclient import TestClient

from prismapme.application import rbac
from prismapme.domain.seguridad.catalogo import MATRIZ_PERMISOS, RolSistema
from prismapme.infrastructure.db.unit_of_work import UnitOfWork


def _crear_establecimiento(cliente: TestClient, nombre: str) -> str:
    respuesta = cliente.post("/api/establecimientos", json={"nombre": nombre})
    assert respuesta.status_code == 201, respuesta.text
    return str(respuesta.json()["id"])


def _crear_anio_activo(cliente: TestClient, establecimiento: str) -> str:
    anio = cliente.post(
        f"/api/establecimientos/{establecimiento}/anios", json={"nombre": "2026"}
    ).json()["id"]
    activar = cliente.post(
        f"/api/establecimientos/{establecimiento}/anios/{anio}/activar"
    )
    assert activar.status_code == 200, activar.text
    return str(anio)


def _usuario_con_rol(
    cliente: TestClient, establecimiento: str, rol: RolSistema
) -> tuple[str, dict[str, str]]:
    correo = f"{rol.value.lower()}.prueba@liceo.cl"
    clave = "clave12345"
    usuario = crear_usuario_en_bd(
        cliente, nombre=rol.value.title(), correo=correo, clave=clave
    )
    asignar = cliente.post(
        f"/api/establecimientos/{establecimiento}/usuarios/{usuario}/roles",
        json={"rol": rol.value},
    )
    assert asignar.status_code == 204, asignar.text
    return usuario, cabecera_de(cliente, correo, clave)


CASOS: list[tuple[str, str, dict[str, Any] | None, str]] = [
    # método, ruta (se formatea con establecimiento y año), cuerpo, permiso exigido
    ("GET", "/api/establecimientos", None, "nucleo.leer"),
    ("POST", "/api/establecimientos", {"nombre": "Otro"}, "nucleo.crear"),
    ("GET", "/api/establecimientos/{e}/anios", None, "nucleo.leer"),
    ("POST", "/api/establecimientos/{e}/anios", {"nombre": "2031"}, "nucleo.crear"),
    (
        "PATCH",
        "/api/establecimientos/{e}/anios/{a}",
        {"nombre": "2026-bis"},
        "nucleo.editar",
    ),
    ("GET", "/api/establecimientos/{e}/usuarios", None, "usuarios.leer"),
    (
        "POST",
        "/api/establecimientos/{e}/usuarios/{u}/roles",
        {"rol": "UTP"},
        "usuarios.administrar",
    ),
    ("GET", "/api/usuarios", None, "usuarios.leer"),
    (
        "GET",
        "/api/auditoria?establecimiento_id={e}",
        None,
        "auditoria.leer",
    ),
    (
        "POST",
        "/api/establecimientos/{e}/accesos",
        {"tipo": "SALIDA", "titulo": "Salida de prueba"},
        "accesos.administrar",
    ),
    ("GET", "/api/establecimientos/{e}/accesos", None, "accesos.leer"),
    ("GET", "/api/establecimientos/{e}/cursos", None, "academico.leer"),
    (
        "POST",
        "/api/establecimientos/{e}/cursos",
        {"anio_escolar_id": "{a}", "nombre": "Curso matriz"},
        "academico.editar",
    ),
    ("GET", "/api/establecimientos/{e}/estudiantes", None, "academico.leer"),
    ("GET", "/api/establecimientos/{e}/apoderados", None, "academico.leer"),
    ("GET", "/api/catalogo/estandares", None, "pme.leer"),
    (
        "GET",
        "/api/establecimientos/{e}/pme?anio_escolar_id={a}",
        None,
        "pme.leer",
    ),
    (
        "GET",
        "/api/establecimientos/{e}/pme/acciones?anio_escolar_id={a}",
        None,
        "pme.leer",
    ),
    (
        "GET",
        "/api/establecimientos/{e}/planes-locales?anio_escolar_id={a}",
        None,
        "pme.leer",
    ),
    (
        "GET",
        "/api/establecimientos/{e}/talleres?anio_escolar_id={a}",
        None,
        "talleres.leer",
    ),
]


@pytest.mark.parametrize("rol", list(RolSistema))
def test_los_permisos_persistidos_coinciden_con_la_matriz(
    cliente_bd: TestClient, rol: RolSistema
) -> None:
    establecimiento = _crear_establecimiento(cliente_bd, f"Liceo {rol.value}")
    usuario, _ = _usuario_con_rol(cliente_bd, establecimiento, rol)

    with UnitOfWork(fabrica_de(cliente_bd)) as uow:
        permisos = rbac.permisos_en(
            uow.requiere_sesion(), usuario, establecimiento
        )

    assert permisos == set(MATRIZ_PERMISOS[rol])


@pytest.mark.parametrize("rol", list(RolSistema))
def test_la_api_respeta_la_matriz_de_permisos(
    cliente_bd: TestClient, rol: RolSistema
) -> None:
    establecimiento = _crear_establecimiento(cliente_bd, f"Liceo {rol.value}")
    anio = _crear_anio_activo(cliente_bd, establecimiento)
    usuario, cabecera = _usuario_con_rol(cliente_bd, establecimiento, rol)
    objetivo = crear_usuario_en_bd(
        cliente_bd,
        nombre="Objetivo",
        correo=f"objetivo-{rol.value.lower()}@liceo.cl",
        clave="objetivo123",
    )

    for metodo, plantilla, cuerpo, permiso in CASOS:
        ruta = plantilla.format(e=establecimiento, a=anio, u=objetivo)
        cuerpo_formateado = (
            {
                clave: (
                    valor.format(e=establecimiento, a=anio, u=objetivo)
                    if isinstance(valor, str)
                    else valor
                )
                for clave, valor in cuerpo.items()
            }
            if cuerpo is not None
            else None
        )
        permitido = permiso in MATRIZ_PERMISOS[rol]
        respuesta = cliente_bd.request(
            metodo, ruta, json=cuerpo_formateado, headers=cabecera
        )
        etiqueta = f"{rol.value} {metodo} {ruta}"

        if permitido:
            assert 200 <= respuesta.status_code < 300, (
                f"{etiqueta}: se esperaba permitido y dio "
                f"{respuesta.status_code} {respuesta.text}"
            )
        else:
            assert respuesta.status_code == 403, (
                f"{etiqueta}: se esperaba 403 y dio "
                f"{respuesta.status_code} {respuesta.text}"
            )

    # El rol asignado no depende de la sesión: revocarlo lo quita en el acto.
    if rol is not RolSistema.SOSTENEDOR:
        revocar = cliente_bd.delete(
            f"/api/establecimientos/{establecimiento}/usuarios/{usuario}/roles/"
            f"{rol.value}"
        )
        assert revocar.status_code == 204
        assert (
            cliente_bd.get(
                f"/api/establecimientos/{establecimiento}/anios", headers=cabecera
            ).status_code
            == 403
        )


def test_los_permisos_globales_suman_todos_los_establecimientos(
    cliente_bd: TestClient,
) -> None:
    a = _crear_establecimiento(cliente_bd, "Liceo A")
    b = _crear_establecimiento(cliente_bd, "Liceo B")
    usuario = crear_usuario_en_bd(
        cliente_bd, nombre="Doble Rol", correo="doble@liceo.cl", clave="doble12345"
    )
    for establecimiento, rol in ((a, "DOCENTE"), (b, "DIRECTOR")):
        respuesta = cliente_bd.post(
            f"/api/establecimientos/{establecimiento}/usuarios/{usuario}/roles",
            json={"rol": rol},
        )
        assert respuesta.status_code == 204, respuesta.text

    with UnitOfWork(fabrica_de(cliente_bd)) as uow:
        globales = rbac.permisos_globales(uow.requiere_sesion(), usuario)

    esperados = set(MATRIZ_PERMISOS[RolSistema.DOCENTE]) | set(
        MATRIZ_PERMISOS[RolSistema.DIRECTOR]
    )
    assert globales == esperados
    # El permiso global no incluye lo que no tiene en ningún establecimiento.
    assert "usuarios.administrar" not in globales
