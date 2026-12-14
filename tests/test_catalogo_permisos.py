"""Pruebas del catálogo de roles y permisos (dominio puro)."""

from __future__ import annotations

from conftest import fabrica_de
from fastapi.testclient import TestClient
from sqlalchemy import select

from prismapme.application import rbac
from prismapme.domain.seguridad.catalogo import (
    MATRIZ_PERMISOS,
    PERMISOS,
    RolSistema,
)
from prismapme.infrastructure.db.models import Permiso, Rol  # noqa: F401
from prismapme.infrastructure.db.unit_of_work import UnitOfWork


def test_hay_cinco_roles_de_sistema() -> None:
    assert len(RolSistema) == 5
    assert set(MATRIZ_PERMISOS) == set(RolSistema)


def test_todos_los_permisos_de_la_matriz_existen_en_el_catalogo() -> None:
    for rol, codigos in MATRIZ_PERMISOS.items():
        desconocidos = codigos - set(PERMISOS)
        assert not desconocidos, f"{rol} referencia permisos inexistentes: {desconocidos}"


def test_todos_los_roles_pueden_leer_el_nucleo() -> None:
    for rol, codigos in MATRIZ_PERMISOS.items():
        assert "nucleo.leer" in codigos, f"{rol} no puede leer el núcleo"


def test_sostenedor_tiene_todos_los_permisos() -> None:
    assert MATRIZ_PERMISOS[RolSistema.SOSTENEDOR] == frozenset(PERMISOS)


def test_docente_no_administra_usuarios_ni_psicosocial() -> None:
    permisos = MATRIZ_PERMISOS[RolSistema.DOCENTE]

    assert "usuarios.administrar" not in permisos
    assert "psicosocial.leer" not in permisos
    assert "nucleo.editar" not in permisos


def test_psicosocial_no_administra_usuarios() -> None:
    permisos = MATRIZ_PERMISOS[RolSistema.PSICOSOCIAL]

    assert "psicosocial.editar" in permisos
    assert "usuarios.administrar" not in permisos
    assert "pme.validar" not in permisos


def test_sembrar_catalogo_es_idempotente(cliente_bd: TestClient) -> None:
    with UnitOfWork(fabrica_de(cliente_bd)) as uow:
        rbac.sembrar_catalogo(uow)
        rbac.sembrar_catalogo(uow)

        sesion = uow.requiere_sesion()
        roles = list(sesion.scalars(select(Rol)))
        permisos = list(sesion.scalars(select(Permiso)))

    assert len(roles) == len(RolSistema)
    assert len(permisos) == len(PERMISOS)


def test_sin_asignacion_no_hay_permisos(cliente_bd: TestClient) -> None:
    with UnitOfWork(fabrica_de(cliente_bd)) as uow:
        permisos = rbac.permisos_en(
            uow.requiere_sesion(), "usuario-sin-rol", "establecimiento-cualquiera"
        )

    assert permisos == set()
