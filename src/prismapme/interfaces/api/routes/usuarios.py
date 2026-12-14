"""Administración de usuarios (F1.5).

Alta, listado y activación/desactivación. La asignación de roles por
establecimiento vive en `/establecimientos/{id}/usuarios`.
"""

from __future__ import annotations

from datetime import datetime

from fastapi import APIRouter, Depends, Request, status
from pydantic import BaseModel, ConfigDict, Field

from prismapme.application import auditoria, usuarios
from prismapme.interfaces.api.dependencias import (
    ExigirPermisoGlobal,
    UowDep,
    UsuarioDep,
    contexto_de,
)

router = APIRouter(prefix="/usuarios", tags=["usuarios"])


class UsuarioCrear(BaseModel):
    nombre: str = Field(min_length=2, max_length=200)
    correo: str = Field(max_length=254, examples=["docente@liceo.cl"])
    clave: str = Field(min_length=8, max_length=200)


class UsuarioActualizar(BaseModel):
    activo: bool


class UsuarioSalida(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    nombre: str
    correo: str
    activo: bool
    creado_en: datetime


@router.get(
    "",
    response_model=list[UsuarioSalida],
    summary="Listar usuarios",
    dependencies=[Depends(ExigirPermisoGlobal("usuarios.leer"))],
)
def listar_usuarios(uow: UowDep) -> list[UsuarioSalida]:
    return [UsuarioSalida.model_validate(usuario) for usuario in usuarios.listar(uow)]


@router.post(
    "",
    response_model=UsuarioSalida,
    status_code=status.HTTP_201_CREATED,
    summary="Crear usuario",
    dependencies=[Depends(ExigirPermisoGlobal("usuarios.administrar"))],
)
def crear_usuario(
    datos: UsuarioCrear, uow: UowDep, usuario: UsuarioDep, request: Request
) -> UsuarioSalida:
    creado = usuarios.crear(
        uow, nombre=datos.nombre, correo=datos.correo, clave=datos.clave
    )
    auditoria.registrar(
        uow,
        contexto=contexto_de(request, usuario),
        accion="usuario.creado",
        entidad="usuario",
        entidad_id=creado.id,
        detalle={"correo": creado.correo},
    )
    return UsuarioSalida.model_validate(creado)


@router.patch(
    "/{usuario_id}",
    response_model=UsuarioSalida,
    summary="Activar o desactivar un usuario",
    description="Desactivar revoca todas sus sesiones abiertas.",
    dependencies=[Depends(ExigirPermisoGlobal("usuarios.administrar"))],
)
def actualizar_usuario(
    usuario_id: str,
    datos: UsuarioActualizar,
    uow: UowDep,
    usuario: UsuarioDep,
    request: Request,
) -> UsuarioSalida:
    actualizado = usuarios.cambiar_activo(uow, usuario_id, activo=datos.activo)
    auditoria.registrar(
        uow,
        contexto=contexto_de(request, usuario),
        accion="usuario.actualizado",
        entidad="usuario",
        entidad_id=actualizado.id,
        detalle={"activo": actualizado.activo},
    )
    return UsuarioSalida.model_validate(actualizado)
