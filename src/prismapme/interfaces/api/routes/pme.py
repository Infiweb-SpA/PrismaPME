"""Catálogo PME: estándares indicativos (T2.1).

Catálogo global de referencia. La lectura exige el permiso `pme.leer` en al
menos un establecimiento del usuario.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from prismapme.application import pme
from prismapme.domain.pme import catalogo
from prismapme.infrastructure.db.models import DimensionEstandar, SubdimensionEstandar
from prismapme.interfaces.api.dependencias import ExigirPermisoGlobal, UowDep

router = APIRouter(prefix="/catalogo", tags=["catálogo PME"])


class EstandarSalida(BaseModel):
    codigo: str
    enunciado: str
    fuente_pagina: int


class SubdimensionSalida(BaseModel):
    numero: int
    nombre: str
    estandares: list[EstandarSalida]


class DimensionSalida(BaseModel):
    numero: int
    nombre: str
    subdimensiones: list[SubdimensionSalida]


class CatalogoSalida(BaseModel):
    fuente_documento: str
    fuente_archivo: str
    total_estandares: int
    dimensiones: list[DimensionSalida]


class EstandarDetalleSalida(EstandarSalida):
    fuente_documento: str
    fuente_archivo: str
    subdimension: str
    dimension: str


@router.get(
    "/estandares",
    response_model=CatalogoSalida,
    summary="Catálogo de estándares indicativos",
    description=(
        "Devuelve las 4 dimensiones, 12 subdimensiones y los 58 estándares "
        "oficiales con la página del PDF de origen."
    ),
    dependencies=[Depends(ExigirPermisoGlobal("pme.leer"))],
)
def obtener_catalogo(uow: UowDep) -> CatalogoSalida:
    dimensiones, subdimensiones, estandares = pme.listar_catalogo(uow)

    por_subdimension: dict[str, list[EstandarSalida]] = {
        subdimension.id: [] for subdimension in subdimensiones
    }
    for estandar in estandares:
        por_subdimension.setdefault(estandar.subdimension_id, []).append(
            EstandarSalida(
                codigo=estandar.codigo,
                enunciado=estandar.enunciado,
                fuente_pagina=estandar.fuente_pagina,
            )
        )

    subdimensiones_por_dimension: dict[str, list[SubdimensionSalida]] = {
        dimension.id: [] for dimension in dimensiones
    }
    for subdimension in subdimensiones:
        subdimensiones_por_dimension.setdefault(subdimension.dimension_id, []).append(
            SubdimensionSalida(
                numero=subdimension.numero,
                nombre=subdimension.nombre,
                estandares=por_subdimension[subdimension.id],
            )
        )

    return CatalogoSalida(
        fuente_documento=catalogo.FUENTE_DOCUMENTO,
        fuente_archivo=catalogo.FUENTE_ARCHIVO,
        total_estandares=len(estandares),
        dimensiones=[
            DimensionSalida(
                numero=dimension.numero,
                nombre=dimension.nombre,
                subdimensiones=subdimensiones_por_dimension[dimension.id],
            )
            for dimension in dimensiones
        ],
    )


@router.get(
    "/estandares/{codigo}",
    response_model=EstandarDetalleSalida,
    summary="Detalle de un estándar",
    dependencies=[Depends(ExigirPermisoGlobal("pme.leer"))],
)
def obtener_estandar(codigo: str, uow: UowDep) -> EstandarDetalleSalida:
    estandar = pme.obtener_estandar(uow, codigo)
    sesion = uow.requiere_sesion()
    subdimension = sesion.get(SubdimensionEstandar, estandar.subdimension_id)
    assert subdimension is not None
    dimension = sesion.get(DimensionEstandar, subdimension.dimension_id)
    return EstandarDetalleSalida(
        codigo=estandar.codigo,
        enunciado=estandar.enunciado,
        fuente_pagina=estandar.fuente_pagina,
        fuente_documento=estandar.fuente_documento,
        fuente_archivo=estandar.fuente_archivo,
        subdimension=subdimension.nombre,
        dimension=dimension.nombre if dimension is not None else "",
    )
