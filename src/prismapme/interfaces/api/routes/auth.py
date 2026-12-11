"""Endpoints de sesión (ADR-004).

- `POST /auth/login`   público
- `POST /auth/refresh` público (el propio refresh token es la credencial)
- `POST /auth/logout`  público e idempotente
- `GET  /auth/yo`      requiere access token
"""

from __future__ import annotations

from datetime import datetime

from fastapi import APIRouter, status
from pydantic import BaseModel, ConfigDict, Field

from prismapme.application import auth
from prismapme.interfaces.api.dependencias import PoliticaDep, UowDep, UsuarioDep

router = APIRouter(prefix="/auth", tags=["sesión"])


class LoginEntrada(BaseModel):
    correo: str = Field(max_length=254, examples=["director@liceo.cl"])
    clave: str = Field(min_length=1, max_length=200)


class RefreshEntrada(BaseModel):
    refresh_token: str = Field(min_length=10)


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


@router.post(
    "/login",
    response_model=TokensSalida,
    summary="Iniciar sesión",
    description="Devuelve un access token corto y un refresh token rotativo.",
)
def login(datos: LoginEntrada, uow: UowDep, politica: PoliticaDep) -> TokensSalida:
    return _salida(
        auth.autenticar(uow, correo=datos.correo, clave=datos.clave, politica=politica)
    )


@router.post(
    "/refresh",
    response_model=TokensSalida,
    summary="Renovar la sesión",
    description="Rota el refresh token: el anterior queda revocado.",
)
def refrescar(
    datos: RefreshEntrada, uow: UowDep, politica: PoliticaDep
) -> TokensSalida:
    return _salida(
        auth.refrescar(uow, token=datos.refresh_token, politica=politica)
    )


@router.post(
    "/logout",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Cerrar sesión",
    description="Revoca el refresh token. Es idempotente.",
)
def logout(datos: RefreshEntrada, uow: UowDep) -> None:
    auth.cerrar_sesion(uow, token=datos.refresh_token)


@router.get(
    "/yo",
    response_model=UsuarioSalida,
    summary="Usuario de la sesión",
)
def yo(usuario: UsuarioDep) -> UsuarioSalida:
    return UsuarioSalida.model_validate(usuario)
