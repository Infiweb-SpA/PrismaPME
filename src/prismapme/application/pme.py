"""Catálogo de estándares indicativos (T2.1)."""

from __future__ import annotations

from sqlalchemy import select

from prismapme.domain.nucleo.reglas import exigir_editable
from prismapme.domain.pme import catalogo
from prismapme.errores import Conflicto, NoEncontrado
from prismapme.infrastructure.db.models import (
    AnioEscolar,
    DimensionEstandar,
    EstandarIndicativo,
    PmeAnual,
    PmeEstandarSeleccionado,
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


# --- selección anual (T2.2) ------------------------------------------------


def _anio_del_establecimiento(
    uow: UnitOfWork, establecimiento_id: str, anio_escolar_id: str
) -> AnioEscolar:
    anio = uow.requiere_sesion().scalars(
        select(AnioEscolar).where(
            AnioEscolar.id == anio_escolar_id,
            AnioEscolar.establecimiento_id == establecimiento_id,
        )
    ).first()
    if anio is None:
        raise NoEncontrado("El año escolar no existe en este establecimiento.")
    return anio


def _anio_editable(
    uow: UnitOfWork, establecimiento_id: str, anio_escolar_id: str
) -> AnioEscolar:
    anio = _anio_del_establecimiento(uow, establecimiento_id, anio_escolar_id)
    exigir_editable(anio.estado)
    return anio


def _pme_anual(
    uow: UnitOfWork, establecimiento_id: str, anio_escolar_id: str
) -> PmeAnual | None:
    return uow.requiere_sesion().scalars(
        select(PmeAnual).where(
            PmeAnual.establecimiento_id == establecimiento_id,
            PmeAnual.anio_escolar_id == anio_escolar_id,
        )
    ).first()


def seleccionar_estandar(
    uow: UnitOfWork,
    *,
    establecimiento_id: str,
    anio_escolar_id: str,
    codigo: str,
) -> tuple[
    PmeEstandarSeleccionado,
    EstandarIndicativo,
    SubdimensionEstandar,
    DimensionEstandar,
]:
    anio = _anio_editable(uow, establecimiento_id, anio_escolar_id)
    estandar = obtener_estandar(uow, codigo)
    sesion = uow.requiere_sesion()

    pme_anual = _pme_anual(uow, establecimiento_id, anio.id)
    if pme_anual is None:
        pme_anual = PmeAnual(
            establecimiento_id=establecimiento_id, anio_escolar_id=anio.id
        )
        sesion.add(pme_anual)
        sesion.flush()

    repetido = sesion.scalars(
        select(PmeEstandarSeleccionado).where(
            PmeEstandarSeleccionado.pme_anual_id == pme_anual.id,
            PmeEstandarSeleccionado.estandar_id == estandar.id,
        )
    ).first()
    if repetido is not None:
        raise Conflicto("El estándar ya está seleccionado en este año escolar.")

    seleccion = PmeEstandarSeleccionado(
        establecimiento_id=establecimiento_id,
        anio_escolar_id=anio.id,
        pme_anual_id=pme_anual.id,
        estandar_id=estandar.id,
    )
    sesion.add(seleccion)
    sesion.flush()

    subdimension = sesion.get(SubdimensionEstandar, estandar.subdimension_id)
    assert subdimension is not None
    dimension = sesion.get(DimensionEstandar, subdimension.dimension_id)
    assert dimension is not None
    return seleccion, estandar, subdimension, dimension


def listar_seleccion(
    uow: UnitOfWork, *, establecimiento_id: str, anio_escolar_id: str
) -> tuple[
    PmeAnual | None,
    list[
        tuple[
            PmeEstandarSeleccionado,
            EstandarIndicativo,
            SubdimensionEstandar,
            DimensionEstandar,
        ]
    ],
]:
    anio = _anio_del_establecimiento(uow, establecimiento_id, anio_escolar_id)
    pme_anual = _pme_anual(uow, establecimiento_id, anio.id)
    if pme_anual is None:
        return None, []

    sesion = uow.requiere_sesion()
    sentencia = (
        select(
            PmeEstandarSeleccionado,
            EstandarIndicativo,
            SubdimensionEstandar,
            DimensionEstandar,
        )
        .join(
            EstandarIndicativo,
            PmeEstandarSeleccionado.estandar_id == EstandarIndicativo.id,
        )
        .join(
            SubdimensionEstandar,
            EstandarIndicativo.subdimension_id == SubdimensionEstandar.id,
        )
        .join(
            DimensionEstandar,
            SubdimensionEstandar.dimension_id == DimensionEstandar.id,
        )
        .where(PmeEstandarSeleccionado.pme_anual_id == pme_anual.id)
        .where(PmeEstandarSeleccionado.establecimiento_id == establecimiento_id)
        .order_by(
            DimensionEstandar.numero,
            SubdimensionEstandar.numero,
            EstandarIndicativo.codigo,
        )
    )
    filas = sesion.execute(sentencia).all()
    return pme_anual, [
        (fila[0], fila[1], fila[2], fila[3]) for fila in filas
    ]


def retirar_estandar(
    uow: UnitOfWork,
    *,
    establecimiento_id: str,
    anio_escolar_id: str,
    codigo: str,
) -> PmeEstandarSeleccionado:
    anio = _anio_editable(uow, establecimiento_id, anio_escolar_id)
    estandar = obtener_estandar(uow, codigo)
    sesion = uow.requiere_sesion()

    pme_anual = _pme_anual(uow, establecimiento_id, anio.id)
    if pme_anual is None:
        raise NoEncontrado("El estándar no está seleccionado en este año escolar.")

    seleccion = sesion.scalars(
        select(PmeEstandarSeleccionado).where(
            PmeEstandarSeleccionado.pme_anual_id == pme_anual.id,
            PmeEstandarSeleccionado.estandar_id == estandar.id,
        )
    ).first()
    if seleccion is None:
        raise NoEncontrado("El estándar no está seleccionado en este año escolar.")

    sesion.delete(seleccion)
    sesion.flush()
    return seleccion
