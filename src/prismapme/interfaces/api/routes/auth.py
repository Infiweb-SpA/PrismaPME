"""Endpoints de sesión (ADR-004).

- `POST /auth/login`   público (limitado por IP)
- `POST /auth/refresh` público (el refresh token es la credencial; puede venir
  en el cuerpo o en la cookie HttpOnly)
- `POST /auth/logout`  público e idempotente; revoca refresh y access
- `GET  /auth/yo`      requiere access token

La cookie del refresh es `HttpOnly`, `SameSite=Lax` y con `Secure` fuera de
local. El access token nunca se persiste en el navegador: vive en memoria y se
recupera con `/auth/refresh`. Eso reduce el daño de un XSS y evita CSRF de
formularios cruzados (Lax no envía la cookie en POST de otro origen).

Los intentos de login (exitosos y fallidos) quedan en el registro de auditoría.
"""

from __future__ import annotations

from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Depends, Request, Response, status
from pydantic import BaseModel, ConfigDict, Field

from prismapme.application import auditoria, auth
from prismapme.errores import ErrorPrisma, NoAutenticado
from prismapme.interfaces.api.dependencias import (
    PoliticaDep,
    UowDep,
    UsuarioDep,
    access_token_opcional,
    contexto_de,
)
from prismapme.interfaces.api.limites import limitar_login

router = APIRouter(prefix="/auth", tags=["sesión"])


class LoginEntrada(BaseModel):
    correo: str = Field(max_length=254, examples=["director@liceo.cl"])
    clave: str = Field(min_length=1, max_length=200)


class RefreshEntrada(BaseModel):
    """El token puede venir en el cuerpo (clientes API) o en la cookie (web)."""

    refresh_token: str | None = Field(default=None, min_length=10)


class UsuarioSalida(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    nombre: str
    correo: str


class TokensSalida(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expira_en: datetime
    usuario: UsuarioSalida


def _salida(par: auth.ParDeTokens) -> TokensSalida:
    return TokensSalida(
        access_token=par.access_token,
        refresh_token=par.refresh_token,
        expira_en=par.expira_en,
        usuario=UsuarioSalida.model_validate(par.usuario),
    )


def _dejar_cookie(
    respuesta: Response, par: auth.ParDeTokens, politica: auth.PoliticaSesion
) -> None:
    respuesta.set_cookie(
        key=politica.nombre_cookie,
        value=par.refresh_token,
        max_age=politica.dias_refresh * 24 * 60 * 60,
        path="/api/auth",
        httponly=True,
        secure=politica.cookie_segura,
        samesite="lax",
    )


def _token_de_entrada(
    datos: RefreshEntrada, request: Request, politica: auth.PoliticaSesion
) -> str:
    token = datos.refresh_token or request.cookies.get(politica.nombre_cookie)
    if not token:
        raise NoAutenticado("La sesión no es válida. Inicia sesión nuevamente.")
    return token


@router.post(
    "/login",
    response_model=TokensSalida,
    summary="Iniciar sesión",
    description=(
        "Devuelve un access token corto y un refresh token rotativo. También "
        "deja el refresh en una cookie HttpOnly para el navegador."
    ),
    dependencies=[Depends(limitar_login)],
)
def login(
    datos: LoginEntrada,
    uow: UowDep,
    politica: PoliticaDep,
    request: Request,
    respuesta: Response,
) -> TokensSalida:
    try:
        par = auth.autenticar(
            uow, correo=datos.correo, clave=datos.clave, politica=politica
        )
    except ErrorPrisma as error:
        auditoria.registrar(
            uow,
            contexto=contexto_de(request),
            accion="sesion.fallida",
            entidad="usuario",
            detalle={"correo": datos.correo, "motivo": error.detalle},
        )
        # El intento fallido debe persistir aunque la petición termine en error.
        uow.confirmar()
        raise

    auditoria.registrar(
        uow,
        contexto=contexto_de(request, par.usuario),
        accion="sesion.iniciada",
        entidad="usuario",
        entidad_id=par.usuario.id,
        detalle={"correo": par.usuario.correo},
    )
    _dejar_cookie(respuesta, par, politica)
    return _salida(par)


@router.post(
    "/refresh",
    response_model=TokensSalida,
    summary="Renovar la sesión",
    description="Rota el refresh token: el anterior queda revocado.",
)
def refrescar(
    datos: RefreshEntrada,
    uow: UowDep,
    politica: PoliticaDep,
    request: Request,
    respuesta: Response,
) -> TokensSalida:
    par = auth.refrescar(
        uow,
        token=_token_de_entrada(datos, request, politica),
        politica=politica,
    )
    _dejar_cookie(respuesta, par, politica)
    return _salida(par)


@router.post(
    "/logout",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Cerrar sesión",
    description=(
        "Revoca el refresh token y el access token presentado. Es idempotente."
    ),
)
def logout(
    datos: RefreshEntrada,
    uow: UowDep,
    politica: PoliticaDep,
    request: Request,
    respuesta: Response,
    access_token: Annotated[str | None, Depends(access_token_opcional)],
) -> None:
    token = datos.refresh_token or request.cookies.get(politica.nombre_cookie)
    usuario_id = auth.cerrar_sesion(
        uow,
        token=token,
        access_token=access_token,
        politica=politica,
    )
    auditoria.registrar(
        uow,
        contexto=auditoria.Contexto(
            usuario_id=usuario_id,
            ip=request.client.host if request.client else None,
            request_id=getattr(request.state, "request_id", None),
        ),
        accion="sesion.cerrada",
        entidad="usuario",
        entidad_id=usuario_id,
    )
    respuesta.delete_cookie(politica.nombre_cookie, path="/api/auth")


@router.get(
    "/yo",
    response_model=UsuarioSalida,
    summary="Usuario de la sesión",
)
def yo(usuario: UsuarioDep) -> UsuarioSalida:
    return UsuarioSalida.model_validate(usuario)
