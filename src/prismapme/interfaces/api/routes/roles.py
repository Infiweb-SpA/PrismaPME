"""Asignación de roles dentro de un establecimiento (F1.3).

La pantalla de administración llega en F1.5; aquí se resuelve la API y las
reglas de autorización.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, status
from pydantic import BaseModel

from prismapme.application import rbac
from prismapme.domain.seguridad.catalogo import RolSistema
from prismapme.interfaces.api.dependencias import ExigirPermiso, UowDep

router = APIRouter(prefix="/establecimientos", tags=["roles"])


class AsignacionSalida(BaseModel):
    usuario_id: str
    nombre: str
    correo: str
    rol: str


class RolEntrada(BaseModel):
    rol: RolSistema


@router.get(
    "/{establecimiento_id}/usuarios",
    response_model=list[AsignacionSalida],
    summary="Listar roles asignados en el establecimiento",
    dependencies=[Depends(ExigirPermiso("usuarios.leer"))],
)
def listar_asignaciones(establecimiento_id: str, uow: UowDep) -> list[AsignacionSalida]:
    return [
        AsignacionSalida(
            usuario_id=asignacion.usuario_id,
            nombre=asignacion.nombre,
            correo=asignacion.correo,
            rol=asignacion.rol,
        )
        for asignacion in rbac.asignaciones_de(uow, establecimiento_id)
    ]


@router.post(
    "/{establecimiento_id}/usuarios/{usuario_id}/roles",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Asignar un rol",
    description="Idempotente: asignar dos veces el mismo rol no hace nada.",
    dependencies=[Depends(ExigirPermiso("usuarios.administrar"))],
)
def asignar_rol(
    establecimiento_id: str, usuario_id: str, datos: RolEntrada, uow: UowDep
) -> None:
    rbac.asignar_rol(
        uow,
        usuario_id=usuario_id,
        rol_nombre=datos.rol.value,
        establecimiento_id=establecimiento_id,
    )


@router.delete(
    "/{establecimiento_id}/usuarios/{usuario_id}/roles/{rol}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Revocar un rol",
    description="Idempotente: revocar un rol que no existe no hace nada.",
    dependencies=[Depends(ExigirPermiso("usuarios.administrar"))],
)
def revocar_rol(
    establecimiento_id: str, usuario_id: str, rol: RolSistema, uow: UowDep
) -> None:
    rbac.revocar_rol(
        uow,
        usuario_id=usuario_id,
        rol_nombre=rol.value,
        establecimiento_id=establecimiento_id,
    )
