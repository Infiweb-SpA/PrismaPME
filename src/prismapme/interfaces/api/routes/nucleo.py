"""Endpoints del núcleo: establecimientos y año escolar.

Cada endpoint declara el permiso que exige. No existe la regla "autenticado =
permitido": sin asignación de rol en el establecimiento, la petición se rechaza
con 403.
"""

from __future__ import annotations

from datetime import date, datetime

from fastapi import APIRouter, Depends, Request, status
from pydantic import BaseModel, ConfigDict, Field

from prismapme.application import auditoria, nucleo, rbac
from prismapme.domain.nucleo.estados import EstadoAnioEscolar
from prismapme.interfaces.api.dependencias import (
    ExigirPermiso,
    ExigirPermisoGlobal,
    UowDep,
    UsuarioDep,
    contexto_de,
)

router = APIRouter(prefix="/establecimientos", tags=["núcleo"])


class EstablecimientoCrear(BaseModel):
    nombre: str = Field(min_length=2, max_length=200, examples=["Liceo Bicentenario"])
    rut: str | None = Field(default=None, max_length=20, examples=["76.543.210-3"])


class EstablecimientoSalida(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    nombre: str
    rut: str | None
    activo: bool
    creado_en: datetime


class AnioCrear(BaseModel):
    nombre: str = Field(min_length=4, max_length=20, examples=["2026"])
    fecha_inicio: date | None = None
    fecha_fin: date | None = None


class AnioActualizar(BaseModel):
    nombre: str | None = Field(default=None, min_length=4, max_length=20)
    fecha_inicio: date | None = None
    fecha_fin: date | None = None


class AnioSalida(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    nombre: str
    estado: EstadoAnioEscolar
    fecha_inicio: date | None
    fecha_fin: date | None
    creado_en: datetime


def _salida_establecimiento(entidad: object) -> EstablecimientoSalida:
    return EstablecimientoSalida.model_validate(entidad)


def _salida_anio(entidad: object) -> AnioSalida:
    return AnioSalida.model_validate(entidad)


@router.get(
    "",
    response_model=list[EstablecimientoSalida],
    summary="Listar establecimientos",
    description="Solo devuelve los establecimientos donde el usuario tiene algún rol.",
    dependencies=[Depends(ExigirPermisoGlobal("nucleo.leer"))],
)
def listar_establecimientos(uow: UowDep, usuario: UsuarioDep) -> list[EstablecimientoSalida]:
    autorizados = rbac.establecimientos_autorizados(uow.requiere_sesion(), usuario.id)
    return [
        _salida_establecimiento(entidad)
        for entidad in nucleo.listar_establecimientos(uow, autorizados=autorizados)
    ]


@router.post(
    "",
    response_model=EstablecimientoSalida,
    status_code=status.HTTP_201_CREATED,
    summary="Crear establecimiento",
    description="El creador queda como Sostenedor del establecimiento nuevo.",
    dependencies=[Depends(ExigirPermisoGlobal("nucleo.crear"))],
)
def crear_establecimiento(
    datos: EstablecimientoCrear, uow: UowDep, usuario: UsuarioDep, request: Request
) -> EstablecimientoSalida:
    entidad = nucleo.crear_establecimiento_con_dueno(
        uow,
        nombre=datos.nombre,
        rut=datos.rut,
        creador_id=usuario.id,
    )
    auditoria.registrar(
        uow,
        contexto=contexto_de(request, usuario),
        accion="establecimiento.creado",
        entidad="establecimiento",
        entidad_id=entidad.id,
        establecimiento_id=entidad.id,
        detalle={"nombre": entidad.nombre, "rut": entidad.rut},
    )
    return _salida_establecimiento(entidad)


@router.get(
    "/{establecimiento_id}",
    response_model=EstablecimientoSalida,
    summary="Obtener establecimiento",
    dependencies=[Depends(ExigirPermiso("nucleo.leer"))],
)
def obtener_establecimiento(establecimiento_id: str, uow: UowDep) -> EstablecimientoSalida:
    return _salida_establecimiento(
        nucleo.obtener_establecimiento(uow, establecimiento_id)
    )


@router.get(
    "/{establecimiento_id}/anios",
    response_model=list[AnioSalida],
    summary="Listar años escolares",
    dependencies=[Depends(ExigirPermiso("nucleo.leer"))],
)
def listar_anios(establecimiento_id: str, uow: UowDep) -> list[AnioSalida]:
    return [_salida_anio(anio) for anio in nucleo.listar_anios(uow, establecimiento_id)]


@router.post(
    "/{establecimiento_id}/anios",
    response_model=AnioSalida,
    status_code=status.HTTP_201_CREATED,
    summary="Crear año escolar",
    dependencies=[Depends(ExigirPermiso("nucleo.crear"))],
)
def crear_anio(
    establecimiento_id: str,
    datos: AnioCrear,
    uow: UowDep,
    usuario: UsuarioDep,
    request: Request,
) -> AnioSalida:
    anio = nucleo.crear_anio(
        uow,
        establecimiento_id,
        nombre=datos.nombre,
        fecha_inicio=datos.fecha_inicio,
        fecha_fin=datos.fecha_fin,
    )
    auditoria.registrar(
        uow,
        contexto=contexto_de(request, usuario),
        accion="anio.creado",
        entidad="anio_escolar",
        entidad_id=anio.id,
        establecimiento_id=establecimiento_id,
        anio_escolar_id=anio.id,
        detalle={"nombre": anio.nombre},
    )
    return _salida_anio(anio)


@router.patch(
    "/{establecimiento_id}/anios/{anio_id}",
    response_model=AnioSalida,
    summary="Actualizar año escolar",
    description="Un año cerrado es de solo lectura y devuelve 409.",
    dependencies=[Depends(ExigirPermiso("nucleo.editar"))],
)
def actualizar_anio(
    establecimiento_id: str,
    anio_id: str,
    datos: AnioActualizar,
    uow: UowDep,
    usuario: UsuarioDep,
    request: Request,
) -> AnioSalida:
    cambios = datos.model_dump(exclude_unset=True)
    anio = nucleo.actualizar_anio(uow, establecimiento_id, anio_id, cambios)
    auditoria.registrar(
        uow,
        contexto=contexto_de(request, usuario),
        accion="anio.actualizado",
        entidad="anio_escolar",
        entidad_id=anio.id,
        establecimiento_id=establecimiento_id,
        anio_escolar_id=anio.id,
        detalle={"campos": sorted(cambios)},
    )
    return _salida_anio(anio)


@router.post(
    "/{establecimiento_id}/anios/{anio_id}/activar",
    response_model=AnioSalida,
    summary="Activar año escolar",
    description="Solo puede haber un año activo por establecimiento.",
    dependencies=[Depends(ExigirPermiso("nucleo.editar"))],
)
def activar_anio(
    establecimiento_id: str, anio_id: str, uow: UowDep, usuario: UsuarioDep, request: Request
) -> AnioSalida:
    anio = nucleo.activar_anio(uow, establecimiento_id, anio_id)
    auditoria.registrar(
        uow,
        contexto=contexto_de(request, usuario),
        accion="anio.activado",
        entidad="anio_escolar",
        entidad_id=anio.id,
        establecimiento_id=establecimiento_id,
        anio_escolar_id=anio.id,
    )
    return _salida_anio(anio)


@router.post(
    "/{establecimiento_id}/anios/{anio_id}/cerrar",
    response_model=AnioSalida,
    summary="Cerrar año escolar",
    description="El año cerrado queda en solo lectura y no se puede reactivar.",
    dependencies=[Depends(ExigirPermiso("nucleo.editar"))],
)
def cerrar_anio(
    establecimiento_id: str, anio_id: str, uow: UowDep, usuario: UsuarioDep, request: Request
) -> AnioSalida:
    anio = nucleo.cerrar_anio(uow, establecimiento_id, anio_id)
    auditoria.registrar(
        uow,
        contexto=contexto_de(request, usuario),
        accion="anio.cerrado",
        entidad="anio_escolar",
        entidad_id=anio.id,
        establecimiento_id=establecimiento_id,
        anio_escolar_id=anio.id,
    )
    return _salida_anio(anio)
