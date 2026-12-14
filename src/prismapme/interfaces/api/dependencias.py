"""Dependencias reutilizables de los routers."""

from __future__ import annotations

from collections.abc import Iterator
from typing import Annotated

from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from prismapme.application import auditoria, auth, rbac
from prismapme.config import Environment, Settings, get_settings
from prismapme.errores import NoAutenticado, NoEncontrado, Prohibido
from prismapme.infrastructure.db.models import (
    AccessTokenRevocado,
    Establecimiento,
    Usuario,
)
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
        intentos_login_por_minuto=ajustes.intentos_login_por_minuto,
        cookie_segura=ajustes.environment is not Environment.LOCAL,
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
    """Resuelve el usuario del `Authorization: Bearer`. Deniega por defecto.

    Además de la firma y la expiración, comprueba la denylist por `jti` y la
    marca de revocación masiva del usuario (logout global, reuso de refresh o
    desactivación).
    """
    if credenciales is None:
        raise NoAutenticado("Se requiere iniciar sesión.")

    datos = leer_access_token(
        credenciales.credentials,
        secreto=politica.secreto,
        algoritmo=politica.algoritmo,
    )

    sesion = uow.requiere_sesion()
    revocado = sesion.scalars(
        select(AccessTokenRevocado).where(AccessTokenRevocado.jti == datos.jti)
    ).first()
    if revocado is not None:
        raise NoAutenticado("La sesión fue revocada. Inicia sesión nuevamente.")

    usuario = auth.usuario_por_id(uow, datos.usuario_id)
    if usuario is None or not usuario.activo:
        raise NoAutenticado("La cuenta no está activa.")

    marca_actual = (
        usuario.sesiones_revocadas_en.isoformat()
        if usuario.sesiones_revocadas_en is not None
        else ""
    )
    if datos.marca_revocacion != marca_actual:
        raise NoAutenticado("La sesión fue revocada. Inicia sesión nuevamente.")

    return usuario


UsuarioDep = Annotated[Usuario, Depends(usuario_actual)]


def access_token_opcional(
    credenciales: Annotated[
        HTTPAuthorizationCredentials | None, Depends(_ESQUEMA_PORTADOR)
    ],
) -> str | None:
    """Token del `Authorization` para operaciones que también aceptan anónimo."""
    return credenciales.credentials if credenciales is not None else None


def contexto_de(request: Request, usuario: Usuario | None = None) -> auditoria.Contexto:
    """Contexto de auditoría: quién, desde qué IP y con qué identificador."""
    return auditoria.Contexto(
        usuario_id=usuario.id if usuario is not None else None,
        ip=request.client.host if request.client else None,
        request_id=getattr(request.state, "request_id", None),
    )


class ExigirPermiso:
    """Exige un permiso dentro del establecimiento indicado en la ruta."""

    def __init__(self, codigo: str) -> None:
        self.codigo = codigo

    def __call__(
        self,
        establecimiento_id: str,
        usuario: UsuarioDep,
        uow: UowDep,
    ) -> None:
        # Sin `Path()`/`Query()`: FastAPI lo toma de la ruta si existe allí y
        # como parámetro de consulta si no (por ejemplo, en /auditoria).
        sesion = uow.requiere_sesion()
        # Distinguir "no existe" de "no tienes permiso": 404 en vez de 403.
        if sesion.get(Establecimiento, establecimiento_id) is None:
            raise NoEncontrado("El establecimiento no existe.")

        permisos = rbac.permisos_en(sesion, usuario.id, establecimiento_id)
        if self.codigo not in permisos:
            raise Prohibido(
                f"Falta el permiso '{self.codigo}' en este establecimiento."
            )

class ExigirPermisoGlobal:
    """Exige un permiso en al menos uno de los establecimientos del usuario."""

    def __init__(self, codigo: str) -> None:
        self.codigo = codigo

    def __call__(self, usuario: UsuarioDep, uow: UowDep) -> None:
        permisos = rbac.permisos_globales(uow.requiere_sesion(), usuario.id)
        if self.codigo not in permisos:
            raise Prohibido(f"Falta el permiso '{self.codigo}'.")
