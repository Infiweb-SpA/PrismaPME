"""Dependencias reutilizables de los routers."""

from __future__ import annotations

from collections.abc import Iterator
from typing import Annotated

from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session, sessionmaker

from prismapme.application import auth
from prismapme.config import Settings, get_settings
from prismapme.errores import NoAutenticado
from prismapme.infrastructure.db.models import Usuario
from prismapme.infrastructure.db.unit_of_work import UnitOfWork
from prismapme.infrastructure.security.tokens import leer_access_token

_ESQUEMA_PORTADOR = HTTPBearer(
    auto_error=False, description="JWT de acceso emitido por /api/auth/login"
)


def obtener_fabrica(request: Request) -> sessionmaker[Session]:
    return request.app.state.fabrica_sesiones


def obtener_uow(request: Request) -> Iterator[UnitOfWork]:
    """Una transacción por petición: commit al responder, rollback si hay error."""
    with UnitOfWork(obtener_fabrica(request)) as uow:
        yield uow


def obtener_politica(
    ajustes: Annotated[Settings, Depends(get_settings)],
) -> auth.PoliticaSesion:
    return auth.PoliticaSesion(
        secreto=ajustes.jwt_secreto,
        algoritmo=ajustes.jwt_algoritmo,
        minutos_access=ajustes.minutos_access,
        dias_refresh=ajustes.dias_refresh,
        intentos_maximos=ajustes.intentos_maximos,
        minutos_bloqueo=ajustes.minutos_bloqueo,
    )


UowDep = Annotated[UnitOfWork, Depends(obtener_uow)]
PoliticaDep = Annotated[auth.PoliticaSesion, Depends(obtener_politica)]


def usuario_actual(
    uow: UowDep,
    politica: PoliticaDep,
    credenciales: Annotated[
        HTTPAuthorizationCredentials | None, Depends(_ESQUEMA_PORTADOR)
    ],
) -> Usuario:
    """Resuelve el usuario del `Authorization: Bearer`. Deniega por defecto."""
    if credenciales is None:
        raise NoAutenticado("Se requiere iniciar sesión.")

    usuario_id = leer_access_token(
        credenciales.credentials,
        secreto=politica.secreto,
        algoritmo=politica.algoritmo,
    )
    usuario = auth.usuario_por_id(uow, usuario_id)
    if usuario is None or not usuario.activo:
        raise NoAutenticado("La cuenta no está activa.")
    return usuario


UsuarioDep = Annotated[Usuario, Depends(usuario_actual)]
