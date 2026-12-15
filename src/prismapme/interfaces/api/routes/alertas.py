"""Configuración de reglas de alerta (T5.0)."""

from __future__ import annotations

from datetime import datetime

from fastapi import APIRouter, Depends, Request, status
from pydantic import BaseModel, ConfigDict, Field

from prismapme.application import alertas, auditoria
from prismapme.domain.alertas import (
    DestinatarioAlerta,
    OperadorAlerta,
    TipoAlerta,
)
from prismapme.interfaces.api.dependencias import (
    ExigirPermiso,
    UowDep,
    UsuarioDep,
    contexto_de,
)

router = APIRouter(prefix="/establecimientos", tags=["Alertas"])


class ReglaAlertaCrear(BaseModel):
    anio_escolar_id: str = Field(min_length=1)
    nombre: str = Field(min_length=2, max_length=160)
    descripcion: str = Field(default="", max_length=1000)
    tipo: TipoAlerta
    operador: OperadorAlerta = OperadorAlerta.MENOR_O_IGUAL
    umbral: float = Field(ge=0, le=100)
    destinatario: DestinatarioAlerta
    activa: bool = True


class ReglaAlertaActualizar(BaseModel):
    nombre: str | None = Field(default=None, min_length=2, max_length=160)
    descripcion: str | None = Field(default=None, max_length=1000)
    tipo: TipoAlerta | None = None
    operador: OperadorAlerta | None = None
    umbral: float | None = Field(default=None, ge=0, le=100)
    destinatario: DestinatarioAlerta | None = None
    activa: bool | None = None


class ReglaAlertaSalida(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    anio_escolar_id: str
    nombre: str
    descripcion: str
    tipo: TipoAlerta
    operador: OperadorAlerta
    umbral: float
    destinatario: DestinatarioAlerta
    activa: bool
    creado_en: datetime
    actualizado_en: datetime


@router.get(
    "/{establecimiento_id}/reglas-alerta",
    response_model=list[ReglaAlertaSalida],
    summary="Listar reglas de alerta",
    description="Filtra por año escolar, tipo, destinatario y activación.",
    dependencies=[Depends(ExigirPermiso("alertas.leer"))],
)
def listar_reglas(
    establecimiento_id: str,
    uow: UowDep,
    anio_escolar_id: str | None = None,
    tipo: TipoAlerta | None = None,
    destinatario: DestinatarioAlerta | None = None,
    activa: bool | None = None,
) -> list[ReglaAlertaSalida]:
    return [
        ReglaAlertaSalida.model_validate(regla)
        for regla in alertas.listar_reglas(
            uow,
            establecimiento_id=establecimiento_id,
            anio_escolar_id=anio_escolar_id,
            tipo=tipo,
            destinatario=destinatario,
            activa=activa,
        )
    ]


@router.post(
    "/{establecimiento_id}/reglas-alerta",
    response_model=ReglaAlertaSalida,
    status_code=status.HTTP_201_CREATED,
    summary="Crear regla de alerta",
    description=(
        "El nombre es único dentro del año escolar. El umbral va en escala 0..100 "
        "y el destinatario es un rol del establecimiento."
    ),
    dependencies=[Depends(ExigirPermiso("alertas.editar"))],
)
def crear_regla(
    establecimiento_id: str,
    datos: ReglaAlertaCrear,
    uow: UowDep,
    usuario: UsuarioDep,
    request: Request,
) -> ReglaAlertaSalida:
    regla = alertas.crear_regla(
        uow,
        establecimiento_id=establecimiento_id,
        anio_escolar_id=datos.anio_escolar_id,
        nombre=datos.nombre,
        descripcion=datos.descripcion,
        tipo=datos.tipo,
        operador=datos.operador,
        umbral=datos.umbral,
        destinatario=datos.destinatario,
        activa=datos.activa,
    )
    auditoria.registrar(
        uow,
        contexto=contexto_de(request, usuario),
        accion="regla_alerta.creada",
        entidad="regla_alerta",
        entidad_id=regla.id,
        establecimiento_id=establecimiento_id,
        anio_escolar_id=regla.anio_escolar_id,
        detalle={
            "nombre": regla.nombre,
            "tipo": regla.tipo.value,
            "destinatario": regla.destinatario.value,
            "umbral": regla.umbral,
            "activa": regla.activa,
        },
    )
    return ReglaAlertaSalida.model_validate(regla)


@router.get(
    "/{establecimiento_id}/reglas-alerta/{regla_id}",
    response_model=ReglaAlertaSalida,
    summary="Detalle de una regla de alerta",
    dependencies=[Depends(ExigirPermiso("alertas.leer"))],
)
def obtener_regla(
    establecimiento_id: str, regla_id: str, uow: UowDep
) -> ReglaAlertaSalida:
    return ReglaAlertaSalida.model_validate(
        alertas.obtener_regla(
            uow, establecimiento_id=establecimiento_id, regla_id=regla_id
        )
    )


@router.patch(
    "/{establecimiento_id}/reglas-alerta/{regla_id}",
    response_model=ReglaAlertaSalida,
    summary="Actualizar regla de alerta",
    dependencies=[Depends(ExigirPermiso("alertas.editar"))],
)
def actualizar_regla(
    establecimiento_id: str,
    regla_id: str,
    datos: ReglaAlertaActualizar,
    uow: UowDep,
    usuario: UsuarioDep,
    request: Request,
) -> ReglaAlertaSalida:
    cambios = datos.model_dump(exclude_unset=True)
    regla = alertas.actualizar_regla(
        uow,
        establecimiento_id=establecimiento_id,
        regla_id=regla_id,
        nombre=cambios.get("nombre"),
        descripcion=cambios.get("descripcion"),
        tipo=cambios.get("tipo"),
        operador=cambios.get("operador"),
        umbral=cambios.get("umbral"),
        destinatario=cambios.get("destinatario"),
        activa=cambios.get("activa"),
    )
    auditoria.registrar(
        uow,
        contexto=contexto_de(request, usuario),
        accion="regla_alerta.actualizada",
        entidad="regla_alerta",
        entidad_id=regla.id,
        establecimiento_id=establecimiento_id,
        anio_escolar_id=regla.anio_escolar_id,
        detalle={"campos": sorted(cambios)},
    )
    return ReglaAlertaSalida.model_validate(regla)


@router.delete(
    "/{establecimiento_id}/reglas-alerta/{regla_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Eliminar regla de alerta",
    dependencies=[Depends(ExigirPermiso("alertas.editar"))],
)
def eliminar_regla(
    establecimiento_id: str,
    regla_id: str,
    uow: UowDep,
    usuario: UsuarioDep,
    request: Request,
) -> None:
    regla = alertas.eliminar_regla(
        uow, establecimiento_id=establecimiento_id, regla_id=regla_id
    )
    auditoria.registrar(
        uow,
        contexto=contexto_de(request, usuario),
        accion="regla_alerta.eliminada",
        entidad="regla_alerta",
        entidad_id=regla.id,
        establecimiento_id=establecimiento_id,
        anio_escolar_id=regla.anio_escolar_id,
        detalle={"nombre": regla.nombre, "tipo": regla.tipo.value},
    )
