"""Acciones PME (T2.3)."""

from __future__ import annotations

from datetime import date, datetime

from fastapi import APIRouter, Depends, Request, status
from pydantic import BaseModel, Field

from prismapme.application import auditoria, pme
from prismapme.infrastructure.db.models import AccionPme
from prismapme.interfaces.api.dependencias import (
    ExigirPermiso,
    UowDep,
    UsuarioDep,
    contexto_de,
)

router = APIRouter(prefix="/establecimientos", tags=["PME"])


class AccionCrear(BaseModel):
    anio_escolar_id: str = Field(min_length=1)
    codigo_estandar: str = Field(min_length=3, max_length=8, examples=["8.2"])
    nombre: str = Field(min_length=2, max_length=200)
    descripcion: str = Field(default="", max_length=2000)
    meta: str = Field(min_length=2, max_length=2000)
    responsable: str = Field(min_length=2, max_length=120)
    fecha_inicio: date | None = None
    fecha_fin: date | None = None
    presupuesto_clp: int = Field(default=0, ge=0)
    requiere_evidencia: bool = False


class AccionActualizar(BaseModel):
    codigo_estandar: str | None = Field(default=None, min_length=3, max_length=8)
    nombre: str | None = Field(default=None, min_length=2, max_length=200)
    descripcion: str | None = Field(default=None, max_length=2000)
    meta: str | None = Field(default=None, min_length=2, max_length=2000)
    responsable: str | None = Field(default=None, min_length=2, max_length=120)
    fecha_inicio: date | None = None
    fecha_fin: date | None = None
    presupuesto_clp: int | None = Field(default=None, ge=0)
    requiere_evidencia: bool | None = None


class AccionSalida(BaseModel):
    id: str
    anio_escolar_id: str
    codigo_estandar: str
    nombre: str
    descripcion: str
    meta: str
    responsable: str
    fecha_inicio: date | None
    fecha_fin: date | None
    presupuesto_clp: int
    requiere_evidencia: bool
    creado_en: datetime


def _salida(accion: AccionPme, codigo_estandar: str) -> AccionSalida:
    return AccionSalida(
        id=accion.id,
        anio_escolar_id=accion.anio_escolar_id,
        codigo_estandar=codigo_estandar,
        nombre=accion.nombre,
        descripcion=accion.descripcion,
        meta=accion.meta,
        responsable=accion.responsable,
        fecha_inicio=accion.fecha_inicio,
        fecha_fin=accion.fecha_fin,
        presupuesto_clp=accion.presupuesto_clp,
        requiere_evidencia=accion.requiere_evidencia,
        creado_en=accion.creado_en,
    )


@router.get(
    "/{establecimiento_id}/pme/acciones",
    response_model=list[AccionSalida],
    summary="Listar acciones PME del año",
    description="Filtra opcionalmente por código de estándar.",
    dependencies=[Depends(ExigirPermiso("pme.leer"))],
)
def listar_acciones(
    establecimiento_id: str,
    anio_escolar_id: str,
    uow: UowDep,
    codigo_estandar: str | None = None,
) -> list[AccionSalida]:
    return [
        _salida(accion, estandar.codigo)
        for accion, estandar in pme.listar_acciones(
            uow,
            establecimiento_id=establecimiento_id,
            anio_escolar_id=anio_escolar_id,
            codigo_estandar=codigo_estandar,
        )
    ]


@router.post(
    "/{establecimiento_id}/pme/acciones",
    response_model=AccionSalida,
    status_code=status.HTTP_201_CREATED,
    summary="Crear acción PME",
    description=(
        "La acción se vincula a un estándar ya seleccionado en el PME del año. "
        "El presupuesto va en CLP entero (ADR-006)."
    ),
    dependencies=[Depends(ExigirPermiso("pme.editar"))],
)
def crear_accion(
    establecimiento_id: str,
    datos: AccionCrear,
    uow: UowDep,
    usuario: UsuarioDep,
    request: Request,
) -> AccionSalida:
    accion, codigo = pme.crear_accion(
        uow,
        establecimiento_id=establecimiento_id,
        anio_escolar_id=datos.anio_escolar_id,
        codigo_estandar=datos.codigo_estandar,
        nombre=datos.nombre,
        descripcion=datos.descripcion,
        meta=datos.meta,
        responsable=datos.responsable,
        fecha_inicio=datos.fecha_inicio,
        fecha_fin=datos.fecha_fin,
        presupuesto_clp=datos.presupuesto_clp,
        requiere_evidencia=datos.requiere_evidencia,
    )
    auditoria.registrar(
        uow,
        contexto=contexto_de(request, usuario),
        accion="pme.accion.creada",
        entidad="pme_accion",
        entidad_id=accion.id,
        establecimiento_id=establecimiento_id,
        anio_escolar_id=accion.anio_escolar_id,
        detalle={"codigo_estandar": codigo, "presupuesto_clp": accion.presupuesto_clp},
    )
    return _salida(accion, codigo)


@router.patch(
    "/{establecimiento_id}/pme/acciones/{accion_id}",
    response_model=AccionSalida,
    summary="Actualizar acción PME",
    dependencies=[Depends(ExigirPermiso("pme.editar"))],
)
def actualizar_accion(
    establecimiento_id: str,
    accion_id: str,
    datos: AccionActualizar,
    uow: UowDep,
    usuario: UsuarioDep,
    request: Request,
) -> AccionSalida:
    cambios = datos.model_dump(exclude_unset=True)
    accion, codigo = pme.actualizar_accion(
        uow,
        establecimiento_id=establecimiento_id,
        accion_id=accion_id,
        codigo_estandar=cambios.get("codigo_estandar"),
        nombre=cambios.get("nombre"),
        descripcion=cambios.get("descripcion"),
        meta=cambios.get("meta"),
        responsable=cambios.get("responsable"),
        fecha_inicio=cambios.get("fecha_inicio"),
        fecha_fin=cambios.get("fecha_fin"),
        presupuesto_clp=cambios.get("presupuesto_clp"),
        requiere_evidencia=cambios.get("requiere_evidencia"),
    )
    auditoria.registrar(
        uow,
        contexto=contexto_de(request, usuario),
        accion="pme.accion.actualizada",
        entidad="pme_accion",
        entidad_id=accion.id,
        establecimiento_id=establecimiento_id,
        anio_escolar_id=accion.anio_escolar_id,
        detalle={"campos": sorted(cambios)},
    )
    return _salida(accion, codigo)


@router.delete(
    "/{establecimiento_id}/pme/acciones/{accion_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Eliminar acción PME",
    dependencies=[Depends(ExigirPermiso("pme.editar"))],
)
def eliminar_accion(
    establecimiento_id: str,
    accion_id: str,
    uow: UowDep,
    usuario: UsuarioDep,
    request: Request,
) -> None:
    accion, codigo = pme.eliminar_accion(
        uow, establecimiento_id=establecimiento_id, accion_id=accion_id
    )
    auditoria.registrar(
        uow,
        contexto=contexto_de(request, usuario),
        accion="pme.accion.eliminada",
        entidad="pme_accion",
        entidad_id=accion.id,
        establecimiento_id=establecimiento_id,
        anio_escolar_id=accion.anio_escolar_id,
        detalle={"codigo_estandar": codigo},
    )
