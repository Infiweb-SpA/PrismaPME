"""Configuración de reglas de alerta por establecimiento y año (T5.0)."""

from __future__ import annotations

from sqlalchemy import select

from prismapme.domain.alertas import (
    DestinatarioAlerta,
    OperadorAlerta,
    TipoAlerta,
    normalizar_descripcion_regla,
    normalizar_nombre_regla,
    validar_umbral,
)
from prismapme.domain.nucleo.reglas import exigir_editable
from prismapme.errores import Conflicto, NoEncontrado
from prismapme.infrastructure.db.models import AnioEscolar, ReglaAlerta
from prismapme.infrastructure.db.repository import RepositorioBase
from prismapme.infrastructure.db.unit_of_work import Alcance, UnitOfWork


def _anio(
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
    anio = _anio(uow, establecimiento_id, anio_escolar_id)
    exigir_editable(anio.estado)
    return anio


def _reglas(
    uow: UnitOfWork, establecimiento_id: str
) -> RepositorioBase[ReglaAlerta]:
    return RepositorioBase(
        ReglaAlerta, uow.requiere_sesion(), Alcance(establecimiento_id)
    )


def _regla(
    uow: UnitOfWork, establecimiento_id: str, regla_id: str
) -> ReglaAlerta:
    regla = _reglas(uow, establecimiento_id).obtener(regla_id)
    if regla is None:
        raise NoEncontrado("La regla de alerta no existe en este establecimiento.")
    return regla


def _exigir_nombre_libre(
    uow: UnitOfWork,
    establecimiento_id: str,
    anio_escolar_id: str,
    nombre: str,
    *,
    excluir_id: str | None = None,
) -> None:
    repetidas = [
        regla
        for regla in _reglas(uow, establecimiento_id).filtrar(
            anio_escolar_id=anio_escolar_id
        )
        if regla.nombre.casefold() == nombre.casefold() and regla.id != excluir_id
    ]
    if repetidas:
        raise Conflicto(
            "Ya existe una regla de alerta con ese nombre en el año escolar."
        )


def crear_regla(
    uow: UnitOfWork,
    *,
    establecimiento_id: str,
    anio_escolar_id: str,
    nombre: str,
    tipo: TipoAlerta,
    operador: OperadorAlerta,
    umbral: float,
    destinatario: DestinatarioAlerta,
    descripcion: str = "",
    activa: bool = True,
) -> ReglaAlerta:
    anio = _anio_editable(uow, establecimiento_id, anio_escolar_id)
    nombre_limpio = normalizar_nombre_regla(nombre)
    _exigir_nombre_libre(uow, establecimiento_id, anio.id, nombre_limpio)
    return _reglas(uow, establecimiento_id).agregar(
        ReglaAlerta(
            anio_escolar_id=anio.id,
            nombre=nombre_limpio,
            descripcion=normalizar_descripcion_regla(descripcion),
            tipo=tipo,
            operador=operador,
            umbral=validar_umbral(umbral),
            destinatario=destinatario,
            activa=activa,
        )
    )


def listar_reglas(
    uow: UnitOfWork,
    *,
    establecimiento_id: str,
    anio_escolar_id: str | None = None,
    tipo: TipoAlerta | None = None,
    destinatario: DestinatarioAlerta | None = None,
    activa: bool | None = None,
) -> list[ReglaAlerta]:
    sentencia = _reglas(uow, establecimiento_id).consulta()
    if anio_escolar_id is not None:
        anio = _anio(uow, establecimiento_id, anio_escolar_id)
        sentencia = sentencia.where(ReglaAlerta.anio_escolar_id == anio.id)
    if tipo is not None:
        sentencia = sentencia.where(ReglaAlerta.tipo == tipo)
    if destinatario is not None:
        sentencia = sentencia.where(ReglaAlerta.destinatario == destinatario)
    if activa is not None:
        sentencia = sentencia.where(ReglaAlerta.activa == activa)
    return list(
        uow.requiere_sesion().scalars(sentencia.order_by(ReglaAlerta.nombre))
    )


def obtener_regla(
    uow: UnitOfWork, *, establecimiento_id: str, regla_id: str
) -> ReglaAlerta:
    return _regla(uow, establecimiento_id, regla_id)


def actualizar_regla(
    uow: UnitOfWork,
    *,
    establecimiento_id: str,
    regla_id: str,
    nombre: str | None = None,
    descripcion: str | None = None,
    tipo: TipoAlerta | None = None,
    operador: OperadorAlerta | None = None,
    umbral: float | None = None,
    destinatario: DestinatarioAlerta | None = None,
    activa: bool | None = None,
) -> ReglaAlerta:
    regla = _regla(uow, establecimiento_id, regla_id)
    _anio_editable(uow, establecimiento_id, regla.anio_escolar_id)

    if nombre is not None:
        nombre_limpio = normalizar_nombre_regla(nombre)
        _exigir_nombre_libre(
            uow,
            establecimiento_id,
            regla.anio_escolar_id,
            nombre_limpio,
            excluir_id=regla.id,
        )
        regla.nombre = nombre_limpio
    if descripcion is not None:
        regla.descripcion = normalizar_descripcion_regla(descripcion)
    if tipo is not None:
        regla.tipo = tipo
    if operador is not None:
        regla.operador = operador
    if umbral is not None:
        regla.umbral = validar_umbral(umbral)
    if destinatario is not None:
        regla.destinatario = destinatario
    if activa is not None:
        regla.activa = activa

    uow.requiere_sesion().flush()
    return regla


def eliminar_regla(
    uow: UnitOfWork, *, establecimiento_id: str, regla_id: str
) -> ReglaAlerta:
    regla = _regla(uow, establecimiento_id, regla_id)
    _anio_editable(uow, establecimiento_id, regla.anio_escolar_id)
    _reglas(uow, establecimiento_id).eliminar(regla)
    return regla
