"""Talleres y salidas pedagógicas (T3.1)."""

from __future__ import annotations

from datetime import date, datetime

from fastapi import APIRouter, Depends, Request, status
from pydantic import BaseModel, Field

from prismapme.application import auditoria, talleres
from prismapme.domain.talleres import TipoTaller
from prismapme.infrastructure.db.models import Taller
from prismapme.interfaces.api.dependencias import (
    ExigirPermiso,
    UowDep,
    UsuarioDep,
    contexto_de,
)

router = APIRouter(prefix="/establecimientos", tags=["Talleres"])


class TallerCrear(BaseModel):
    anio_escolar_id: str = Field(min_length=1)
    accion_pme_id: str = Field(min_length=1)
    tipo: TipoTaller
    nombre: str = Field(min_length=2, max_length=200)
    descripcion: str = Field(default="", max_length=2000)
    fecha_inicio: date | None = None
    fecha_fin: date | None = None
    lugar: str = Field(default="", max_length=160)
    responsable: str = Field(default="", max_length=120)


class AccesoTallerCrear(BaseModel):
    minutos_vigencia: int = Field(
        default=30,
        ge=1,
        le=480,
    )


class AccesoTallerSalida(BaseModel):
    sesion_publica_id: str
    token: str
    expira_en: datetime


class TallerActualizar(BaseModel):
    accion_pme_id: str | None = Field(default=None, min_length=1)
    tipo: TipoTaller | None = None
    nombre: str | None = Field(default=None, min_length=2, max_length=200)
    descripcion: str | None = Field(default=None, max_length=2000)
    fecha_inicio: date | None = None
    fecha_fin: date | None = None
    lugar: str | None = Field(default=None, max_length=160)
    responsable: str | None = Field(default=None, max_length=120)


class TallerSalida(BaseModel):
    id: str
    anio_escolar_id: str
    accion_pme_id: str
    codigo_estandar: str
    tipo: TipoTaller
    nombre: str
    descripcion: str
    fecha_inicio: date | None
    fecha_fin: date | None
    lugar: str
    responsable: str
    sesion_publica_id: str | None
    creado_en: datetime


def _salida(taller: Taller, codigo_estandar: str) -> TallerSalida:
    return TallerSalida(
        id=taller.id,
        anio_escolar_id=taller.anio_escolar_id,
        accion_pme_id=taller.accion_pme_id,
        codigo_estandar=codigo_estandar,
        tipo=taller.tipo,
        nombre=taller.nombre,
        descripcion=taller.descripcion,
        fecha_inicio=taller.fecha_inicio,
        fecha_fin=taller.fecha_fin,
        lugar=taller.lugar,
        responsable=taller.responsable,
        sesion_publica_id=taller.sesion_publica_id,
        creado_en=taller.creado_en,
    )


@router.get(
    "/{establecimiento_id}/talleres",
    response_model=list[TallerSalida],
    summary="Listar talleres y salidas del año",
    description="Filtra opcionalmente por tipo y por acción PME.",
    dependencies=[Depends(ExigirPermiso("talleres.leer"))],
)
def listar_talleres(
    establecimiento_id: str,
    anio_escolar_id: str,
    uow: UowDep,
    tipo: TipoTaller | None = None,
    accion_pme_id: str | None = None,
) -> list[TallerSalida]:
    return [
        _salida(taller, codigo)
        for taller, codigo in talleres.listar_talleres(
            uow,
            establecimiento_id=establecimiento_id,
            anio_escolar_id=anio_escolar_id,
            tipo=tipo,
            accion_pme_id=accion_pme_id,
        )
    ]


@router.post(
    "/{establecimiento_id}/talleres",
    response_model=TallerSalida,
    status_code=status.HTTP_201_CREATED,
    summary="Crear taller o salida pedagógica",
    description="Se vincula a una acción PME del mismo año escolar.",
    dependencies=[Depends(ExigirPermiso("talleres.editar"))],
)
def crear_taller(
    establecimiento_id: str,
    datos: TallerCrear,
    uow: UowDep,
    usuario: UsuarioDep,
    request: Request,
) -> TallerSalida:
    taller, codigo = talleres.crear_taller(
        uow,
        establecimiento_id=establecimiento_id,
        anio_escolar_id=datos.anio_escolar_id,
        accion_pme_id=datos.accion_pme_id,
        tipo=datos.tipo,
        nombre=datos.nombre,
        descripcion=datos.descripcion,
        fecha_inicio=datos.fecha_inicio,
        fecha_fin=datos.fecha_fin,
        lugar=datos.lugar,
        responsable=datos.responsable,
    )
    auditoria.registrar(
        uow,
        contexto=contexto_de(request, usuario),
        accion="taller.creado",
        entidad="taller",
        entidad_id=taller.id,
        establecimiento_id=establecimiento_id,
        anio_escolar_id=taller.anio_escolar_id,
        detalle={
            "tipo": taller.tipo.value,
            "accion_pme_id": taller.accion_pme_id,
            "codigo_estandar": codigo,
        },
    )
    return _salida(taller, codigo)


@router.patch(
    "/{establecimiento_id}/talleres/{taller_id}",
    response_model=TallerSalida,
    summary="Actualizar taller o salida",
    dependencies=[Depends(ExigirPermiso("talleres.editar"))],
)
def actualizar_taller(
    establecimiento_id: str,
    taller_id: str,
    datos: TallerActualizar,
    uow: UowDep,
    usuario: UsuarioDep,
    request: Request,
) -> TallerSalida:
    cambios = datos.model_dump(exclude_unset=True)
    taller, codigo = talleres.actualizar_taller(
        uow,
        establecimiento_id=establecimiento_id,
        taller_id=taller_id,
        accion_pme_id=cambios.get("accion_pme_id"),
        tipo=cambios.get("tipo"),
        nombre=cambios.get("nombre"),
        descripcion=cambios.get("descripcion"),
        fecha_inicio=cambios.get("fecha_inicio"),
        fecha_fin=cambios.get("fecha_fin"),
        lugar=cambios.get("lugar"),
        responsable=cambios.get("responsable"),
    )
    auditoria.registrar(
        uow,
        contexto=contexto_de(request, usuario),
        accion="taller.actualizado",
        entidad="taller",
        entidad_id=taller.id,
        establecimiento_id=establecimiento_id,
        anio_escolar_id=taller.anio_escolar_id,
        detalle={"campos": sorted(cambios)},
    )
    return _salida(taller, codigo)


@router.delete(
    "/{establecimiento_id}/talleres/{taller_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Eliminar taller o salida",
    dependencies=[Depends(ExigirPermiso("talleres.editar"))],
)
def eliminar_taller(
    establecimiento_id: str,
    taller_id: str,
    uow: UowDep,
    usuario: UsuarioDep,
    request: Request,
) -> None:
    taller, codigo = talleres.eliminar_taller(
        uow, establecimiento_id=establecimiento_id, taller_id=taller_id
    )
    auditoria.registrar(
        uow,
        contexto=contexto_de(request, usuario),
        accion="taller.eliminado",
        entidad="taller",
        entidad_id=taller.id,
        establecimiento_id=establecimiento_id,
        anio_escolar_id=taller.anio_escolar_id,
        detalle={"codigo_estandar": codigo},
    )


@router.post(
    "/{establecimiento_id}/talleres/{taller_id}/acceso",
    response_model=AccesoTallerSalida,
    status_code=status.HTTP_201_CREATED,
    summary="Generar enlace QR de asistencia al taller o salida",
    description=(
        "Reutiliza el acceso público de F1.6 (tipo SALIDA) y la evidencia de F1.7. "
        "El token se devuelve una sola vez y hay un enlace por taller."
    ),
    dependencies=[Depends(ExigirPermiso("talleres.editar"))],
)
def crear_acceso_taller(
    establecimiento_id: str,
    taller_id: str,
    datos: AccesoTallerCrear,
    uow: UowDep,
    usuario: UsuarioDep,
    request: Request,
) -> AccesoTallerSalida:
    creado = talleres.crear_acceso_taller(
        uow,
        establecimiento_id=establecimiento_id,
        taller_id=taller_id,
        creada_por_id=usuario.id,
        minutos_vigencia=datos.minutos_vigencia,
    )
    auditoria.registrar(
        uow,
        contexto=contexto_de(request, usuario),
        accion="taller.acceso.creado",
        entidad="taller",
        entidad_id=taller_id,
        establecimiento_id=establecimiento_id,
        anio_escolar_id=creado.sesion.anio_escolar_id,
        detalle={"sesion_publica_id": creado.sesion.id},
    )
    return AccesoTallerSalida(
        sesion_publica_id=creado.sesion.id,
        token=creado.token,
        expira_en=creado.sesion.expira_en,
    )
