"""Enlaces públicos: salidas, reuniones y entrevistas (F1.6).

El token se devuelve **una sola vez**, al crear el enlace. Después no se puede
recuperar: en base solo está su hash. Si se pierde, se crea otro.
"""

from __future__ import annotations

from datetime import datetime

from fastapi import APIRouter, Depends, Request, status
from pydantic import BaseModel, ConfigDict, Field

from prismapme.application import accesos, auditoria
from prismapme.domain.accesos import TipoAcceso
from prismapme.interfaces.api.dependencias import (
    ExigirPermiso,
    UowDep,
    UsuarioDep,
    contexto_de,
)

router = APIRouter(prefix="/establecimientos", tags=["accesos"])


class AccesoCrear(BaseModel):
    tipo: TipoAcceso
    titulo: str = Field(min_length=3, max_length=200)
    minutos_vigencia: int = Field(
        default=accesos.MINUTOS_POR_DEFECTO,
        ge=1,
        le=accesos.MINUTOS_MAXIMOS,
    )


class SesionSalida(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    tipo: TipoAcceso
    titulo: str
    expira_en: datetime
    cerrada_en: datetime | None
    creado_en: datetime


class AccesoCreadoSalida(SesionSalida):
    token: str = Field(
        description=(
            "Token en claro. No se puede volver a obtener: "
            "guárdalo o comparte el enlace ahora."
        )
    )


class RegistroSalida(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    run: str
    nombre: str
    creado_en: datetime


@router.post(
    "/{establecimiento_id}/accesos",
    response_model=AccesoCreadoSalida,
    status_code=status.HTTP_201_CREATED,
    summary="Crear enlace público",
    description=(
        "Requiere un año escolar activo. El enlace es reutilizable "
        "hasta que expire o se cierre."
    ),
    dependencies=[Depends(ExigirPermiso("accesos.administrar"))],
)
def crear_acceso(
    establecimiento_id: str,
    datos: AccesoCrear,
    uow: UowDep,
    usuario: UsuarioDep,
    request: Request,
) -> AccesoCreadoSalida:
    creado = accesos.crear(
        uow,
        establecimiento_id=establecimiento_id,
        tipo=datos.tipo,
        titulo=datos.titulo,
        creada_por_id=usuario.id,
        minutos_vigencia=datos.minutos_vigencia,
    )
    auditoria.registrar(
        uow,
        contexto=contexto_de(request, usuario),
        accion="acceso.creado",
        entidad="sesion_publica",
        entidad_id=creado.sesion.id,
        establecimiento_id=establecimiento_id,
        anio_escolar_id=creado.sesion.anio_escolar_id,
        detalle={"tipo": creado.sesion.tipo.value, "minutos": datos.minutos_vigencia},
    )
    salida = SesionSalida.model_validate(creado.sesion)
    return AccesoCreadoSalida(**salida.model_dump(), token=creado.token)


@router.get(
    "/{establecimiento_id}/accesos",
    response_model=list[SesionSalida],
    summary="Listar enlaces públicos",
    dependencies=[Depends(ExigirPermiso("accesos.leer"))],
)
def listar_accesos(establecimiento_id: str, uow: UowDep) -> list[SesionSalida]:
    return [
        SesionSalida.model_validate(sesion)
        for sesion in accesos.listar(uow, establecimiento_id)
    ]


@router.post(
    "/{establecimiento_id}/accesos/{sesion_id}/cerrar",
    response_model=SesionSalida,
    summary="Cerrar un enlace",
    description="Después de cerrarlo, el enlace deja de aceptar registros.",
    dependencies=[Depends(ExigirPermiso("accesos.administrar"))],
)
def cerrar_acceso(
    establecimiento_id: str,
    sesion_id: str,
    uow: UowDep,
    usuario: UsuarioDep,
    request: Request,
) -> SesionSalida:
    sesion = accesos.cerrar(
        uow, establecimiento_id=establecimiento_id, sesion_id=sesion_id
    )
    auditoria.registrar(
        uow,
        contexto=contexto_de(request, usuario),
        accion="acceso.cerrado",
        entidad="sesion_publica",
        entidad_id=sesion.id,
        establecimiento_id=establecimiento_id,
    )
    return SesionSalida.model_validate(sesion)


@router.get(
    "/{establecimiento_id}/accesos/{sesion_id}/registros",
    response_model=list[RegistroSalida],
    summary="Listar los registros de un enlace",
    dependencies=[Depends(ExigirPermiso("accesos.leer"))],
)
def listar_registros(
    establecimiento_id: str, sesion_id: str, uow: UowDep
) -> list[RegistroSalida]:
    return [
        RegistroSalida.model_validate(registro)
        for registro in accesos.registros(
            uow, establecimiento_id=establecimiento_id, sesion_id=sesion_id
        )
    ]
