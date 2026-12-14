"""Catálogo de estándares indicativos (T2.1)."""

from __future__ import annotations

from sqlalchemy import select

from prismapme.domain.pme import catalogo
from prismapme.errores import NoEncontrado
from prismapme.infrastructure.db.models import (
    DimensionEstandar,
    EstandarIndicativo,
    SubdimensionEstandar,
)
from prismapme.infrastructure.db.unit_of_work import UnitOfWork


def sembrar_catalogo(uow: UnitOfWork) -> None:
    """Carga o actualiza el catálogo oficial. Idempotente."""
    sesion = uow.requiere_sesion()

    dimensiones: dict[int, DimensionEstandar] = {
        d.numero: d for d in sesion.scalars(select(DimensionEstandar))
    }
    for fuente_dim in catalogo.DIMENSIONES:
        dim_existente = dimensiones.get(fuente_dim.numero)
        if dim_existente is None:
            nueva_dim = DimensionEstandar(
                numero=fuente_dim.numero, nombre=fuente_dim.nombre
            )
            sesion.add(nueva_dim)
            dimensiones[fuente_dim.numero] = nueva_dim
        else:
            dim_existente.nombre = fuente_dim.nombre
    sesion.flush()

    subdimensiones: dict[int, SubdimensionEstandar] = {
        s.numero: s for s in sesion.scalars(select(SubdimensionEstandar))
    }
    for fuente_dim in catalogo.DIMENSIONES:
        for fuente_sub in fuente_dim.subdimensiones:
            sub_existente = subdimensiones.get(fuente_sub.numero)
            if sub_existente is None:
                nueva_sub = SubdimensionEstandar(
                    numero=fuente_sub.numero,
                    nombre=fuente_sub.nombre,
                    dimension_id=dimensiones[fuente_dim.numero].id,
                )
                sesion.add(nueva_sub)
                subdimensiones[fuente_sub.numero] = nueva_sub
            else:
                sub_existente.nombre = fuente_sub.nombre
                sub_existente.dimension_id = dimensiones[fuente_dim.numero].id
    sesion.flush()

    estandares: dict[str, EstandarIndicativo] = {
        e.codigo: e for e in sesion.scalars(select(EstandarIndicativo))
    }
    for fuente_dim in catalogo.DIMENSIONES:
        for fuente_sub in fuente_dim.subdimensiones:
            for codigo, enunciado, pagina in fuente_sub.estandares:
                est_existente = estandares.get(codigo)
                if est_existente is None:
                    nuevo_est = EstandarIndicativo(
                        codigo=codigo,
                        subdimension_id=subdimensiones[fuente_sub.numero].id,
                        enunciado=enunciado,
                        fuente_documento=catalogo.FUENTE_DOCUMENTO,
                        fuente_archivo=catalogo.FUENTE_ARCHIVO,
                        fuente_pagina=pagina,
                    )
                    sesion.add(nuevo_est)
                    estandares[codigo] = nuevo_est
                else:
                    est_existente.subdimension_id = subdimensiones[
                        fuente_sub.numero
                    ].id
                    est_existente.enunciado = enunciado
                    est_existente.fuente_documento = catalogo.FUENTE_DOCUMENTO
                    est_existente.fuente_archivo = catalogo.FUENTE_ARCHIVO
                    est_existente.fuente_pagina = pagina
    sesion.flush()


def listar_catalogo(
    uow: UnitOfWork,
) -> tuple[
    list[DimensionEstandar],
    list[SubdimensionEstandar],
    list[EstandarIndicativo],
]:
    sesion = uow.requiere_sesion()
    dimensiones = list(
        sesion.scalars(select(DimensionEstandar).order_by(DimensionEstandar.numero))
    )
    subdimensiones = list(
        sesion.scalars(
            select(SubdimensionEstandar).order_by(SubdimensionEstandar.numero)
        )
    )
    estandares = list(
        sesion.scalars(select(EstandarIndicativo).order_by(EstandarIndicativo.codigo))
    )
    return dimensiones, subdimensiones, estandares


def obtener_estandar(uow: UnitOfWork, codigo: str) -> EstandarIndicativo:
    estandar = uow.requiere_sesion().scalars(
        select(EstandarIndicativo).where(EstandarIndicativo.codigo == codigo)
    ).first()
    if estandar is None:
        raise NoEncontrado("El estándar no existe en el catálogo.")
    return estandar
