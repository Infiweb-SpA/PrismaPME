"""Selección anual de estándares del PME (T2.2)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Request, status
from pydantic import BaseModel, Field

from prismapme.application import auditoria, pme
from prismapme.infrastructure.db.models import (
    DimensionEstandar,
    EstandarIndicativo,
    SubdimensionEstandar,
)
from prismapme.interfaces.api.dependencias import (
    ExigirPermiso,
    UowDep,
    UsuarioDep,
    contexto_de,
)

router = APIRouter(prefix="/establecimientos", tags=["PME"])


class SeleccionCrear(BaseModel):
    anio_escolar_id: str = Field(min_length=1)
    codigo: str = Field(min_length=3, max_length=8, examples=["8.2"])


class EstandarSeleccionadoSalida(BaseModel):
    codigo: str
    enunciado: str
    fuente_pagina: int
    subdimension: str
    dimension: str


class SeleccionSalida(BaseModel):
    anio_escolar_id: str
    pme_anual_id: str | None
    total: int
    estandares: list[EstandarSeleccionadoSalida]


def _salida_estandar(
    estandar: EstandarIndicativo,
    subdimension: SubdimensionEstandar,
    dimension: DimensionEstandar,
) -> EstandarSeleccionadoSalida:
    return EstandarSeleccionadoSalida(
        codigo=estandar.codigo,
        enunciado=estandar.enunciado,
        fuente_pagina=estandar.fuente_pagina,
        subdimension=subdimension.nombre,
        dimension=dimension.nombre,
    )


@router.get(
    "/{establecimiento_id}/pme",
    response_model=SeleccionSalida,
    summary="Selección anual de estándares",
    dependencies=[Depends(ExigirPermiso("pme.leer"))],
)
def obtener_seleccion(
    establecimiento_id: str,
    anio_escolar_id: str,
    uow: UowDep,
) -> SeleccionSalida:
    pme_anual, filas = pme.listar_seleccion(
        uow,
        establecimiento_id=establecimiento_id,
        anio_escolar_id=anio_escolar_id,
    )
    return SeleccionSalida(
        anio_escolar_id=anio_escolar_id,
        pme_anual_id=pme_anual.id if pme_anual is not None else None,
        total=len(filas),
        estandares=[
            _salida_estandar(estandar, subdimension, dimension)
            for _, estandar, subdimension, dimension in filas
        ],
    )


@router.post(
    "/{establecimiento_id}/pme/estandares",
    response_model=EstandarSeleccionadoSalida,
    status_code=status.HTTP_201_CREATED,
    summary="Seleccionar un estándar para el PME del año",
    description=(
        "Crea el PME anual si no existe. Un estándar no se repite en el mismo año "
        "y el año debe estar editable."
    ),
    dependencies=[Depends(ExigirPermiso("pme.editar"))],
)
def seleccionar_estandar(
    establecimiento_id: str,
    datos: SeleccionCrear,
    uow: UowDep,
    usuario: UsuarioDep,
    request: Request,
) -> EstandarSeleccionadoSalida:
    seleccion, estandar, subdimension, dimension = pme.seleccionar_estandar(
        uow,
        establecimiento_id=establecimiento_id,
        anio_escolar_id=datos.anio_escolar_id,
        codigo=datos.codigo,
    )
    auditoria.registrar(
        uow,
        contexto=contexto_de(request, usuario),
        accion="pme.estandar.seleccionado",
        entidad="pme_estandar_seleccionado",
        entidad_id=seleccion.id,
        establecimiento_id=establecimiento_id,
        anio_escolar_id=seleccion.anio_escolar_id,
        detalle={"codigo": estandar.codigo},
    )
    return _salida_estandar(estandar, subdimension, dimension)


@router.delete(
    "/{establecimiento_id}/pme/estandares/{codigo}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Retirar un estándar de la selección anual",
    dependencies=[Depends(ExigirPermiso("pme.editar"))],
)
def retirar_estandar(
    establecimiento_id: str,
    codigo: str,
    anio_escolar_id: str,
    uow: UowDep,
    usuario: UsuarioDep,
    request: Request,
) -> None:
    seleccion = pme.retirar_estandar(
        uow,
        establecimiento_id=establecimiento_id,
        anio_escolar_id=anio_escolar_id,
        codigo=codigo,
    )
    auditoria.registrar(
        uow,
        contexto=contexto_de(request, usuario),
        accion="pme.estandar.retirado",
        entidad="pme_estandar_seleccionado",
        entidad_id=seleccion.id,
        establecimiento_id=establecimiento_id,
        anio_escolar_id=seleccion.anio_escolar_id,
        detalle={"codigo": codigo},
    )
