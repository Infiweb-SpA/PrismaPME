"""Derivación y seguimiento psicosocial (T5.2, ADR-008)."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, date, datetime

from sqlalchemy import select

from prismapme.domain.nucleo.reglas import exigir_editable
from prismapme.domain.psicosocial import (
    LARGO_MAXIMO_MOTIVO,
    LARGO_MAXIMO_SEGUIMIENTO,
    LARGO_MAXIMO_TEXTO_FICHA,
    EstadoDerivacion,
    exigir_transicion,
    normalizar_texto_clinico,
)
from prismapme.errores import NoEncontrado
from prismapme.infrastructure.db.models import (
    AnioEscolar,
    Curso,
    DerivacionPsicosocial,
    Estudiante,
    FichaPsicosocial,
    SeguimientoPsicosocial,
)
from prismapme.infrastructure.db.repository import RepositorioBase
from prismapme.infrastructure.db.unit_of_work import Alcance, UnitOfWork
from prismapme.infrastructure.security.campos import cifrar_campo, descifrar_campo


@dataclass(frozen=True)
class FichaVista:
    id: str
    antecedentes: str
    observaciones: str
    plan_intervencion: str
    creado_en: datetime
    actualizado_en: datetime


@dataclass(frozen=True)
class SeguimientoVista:
    id: str
    fecha: date
    descripcion: str
    creado_en: datetime


@dataclass(frozen=True)
class DetalleDerivacion:
    derivacion: DerivacionPsicosocial
    estudiante: Estudiante
    curso: Curso
    motivo: str
    ficha: FichaVista | None
    seguimientos: list[SeguimientoVista]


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


def _derivacion(
    uow: UnitOfWork, establecimiento_id: str, derivacion_id: str
) -> DerivacionPsicosocial:
    derivacion = RepositorioBase(
        DerivacionPsicosocial,
        uow.requiere_sesion(),
        Alcance(establecimiento_id),
    ).obtener(derivacion_id)
    if derivacion is None:
        raise NoEncontrado("La derivación no existe en este establecimiento.")
    return derivacion


def _estudiante_del_anio(
    uow: UnitOfWork, establecimiento_id: str, anio_escolar_id: str, estudiante_id: str
) -> Estudiante:
    estudiante = uow.requiere_sesion().scalars(
        select(Estudiante).where(
            Estudiante.id == estudiante_id,
            Estudiante.establecimiento_id == establecimiento_id,
            Estudiante.anio_escolar_id == anio_escolar_id,
        )
    ).first()
    if estudiante is None:
        raise NoEncontrado("El estudiante no existe en el año escolar indicado.")
    return estudiante


def crear_derivacion(
    uow: UnitOfWork,
    *,
    establecimiento_id: str,
    anio_escolar_id: str,
    estudiante_id: str,
    motivo: str,
    creada_por_id: str | None = None,
) -> DerivacionPsicosocial:
    anio = _anio_editable(uow, establecimiento_id, anio_escolar_id)
    estudiante = _estudiante_del_anio(
        uow, establecimiento_id, anio.id, estudiante_id
    )
    limpio = normalizar_texto_clinico(
        motivo, campo="motivo", maximo=LARGO_MAXIMO_MOTIVO, obligatorio=True
    )
    derivacion = DerivacionPsicosocial(
        establecimiento_id=establecimiento_id,
        anio_escolar_id=anio.id,
        estudiante_id=estudiante.id,
        creada_por_id=creada_por_id,
        motivo=cifrar_campo(limpio),
        estado=EstadoDerivacion.PENDIENTE,
    )
    uow.requiere_sesion().add(derivacion)
    uow.requiere_sesion().flush()
    return derivacion


def listar_derivaciones(
    uow: UnitOfWork,
    *,
    establecimiento_id: str,
    anio_escolar_id: str,
    estado: EstadoDerivacion | None = None,
    estudiante_id: str | None = None,
) -> list[tuple[DerivacionPsicosocial, Estudiante, Curso]]:
    anio = _anio(uow, establecimiento_id, anio_escolar_id)
    sentencia = (
        select(DerivacionPsicosocial, Estudiante, Curso)
        .join(Estudiante, DerivacionPsicosocial.estudiante_id == Estudiante.id)
        .join(Curso, Estudiante.curso_id == Curso.id)
        .where(
            DerivacionPsicosocial.establecimiento_id == establecimiento_id,
            DerivacionPsicosocial.anio_escolar_id == anio.id,
            Estudiante.establecimiento_id == establecimiento_id,
            Curso.establecimiento_id == establecimiento_id,
        )
    )
    if estado is not None:
        sentencia = sentencia.where(DerivacionPsicosocial.estado == estado)
    if estudiante_id is not None:
        sentencia = sentencia.where(
            DerivacionPsicosocial.estudiante_id == estudiante_id
        )
    filas = uow.requiere_sesion().execute(
        sentencia.order_by(DerivacionPsicosocial.creado_en.desc())
    ).all()
    return [(fila[0], fila[1], fila[2]) for fila in filas]


def _ficha_vista(ficha: FichaPsicosocial) -> FichaVista:
    return FichaVista(
        id=ficha.id,
        antecedentes=descifrar_campo(ficha.antecedentes),
        observaciones=descifrar_campo(ficha.observaciones),
        plan_intervencion=descifrar_campo(ficha.plan_intervencion),
        creado_en=ficha.creado_en,
        actualizado_en=ficha.actualizado_en,
    )


def _seguimiento_vista(seguimiento: SeguimientoPsicosocial) -> SeguimientoVista:
    return SeguimientoVista(
        id=seguimiento.id,
        fecha=seguimiento.fecha,
        descripcion=descifrar_campo(seguimiento.descripcion),
        creado_en=seguimiento.creado_en,
    )


def detalle_derivacion(
    uow: UnitOfWork, *, establecimiento_id: str, derivacion_id: str
) -> DetalleDerivacion:
    derivacion = _derivacion(uow, establecimiento_id, derivacion_id)
    sesion = uow.requiere_sesion()
    fila = sesion.execute(
        select(Estudiante, Curso)
        .join(Curso, Estudiante.curso_id == Curso.id)
        .where(
            Estudiante.id == derivacion.estudiante_id,
            Estudiante.establecimiento_id == establecimiento_id,
            Curso.establecimiento_id == establecimiento_id,
        )
    ).first()
    assert fila is not None
    ficha = sesion.scalars(
        select(FichaPsicosocial).where(
            FichaPsicosocial.derivacion_id == derivacion.id,
            FichaPsicosocial.establecimiento_id == establecimiento_id,
        )
    ).first()
    seguimientos = list(
        sesion.scalars(
            select(SeguimientoPsicosocial)
            .where(
                SeguimientoPsicosocial.derivacion_id == derivacion.id,
                SeguimientoPsicosocial.establecimiento_id == establecimiento_id,
            )
            .order_by(
                SeguimientoPsicosocial.fecha, SeguimientoPsicosocial.creado_en
            )
        )
    )
    return DetalleDerivacion(
        derivacion=derivacion,
        estudiante=fila[0],
        curso=fila[1],
        motivo=descifrar_campo(derivacion.motivo),
        ficha=_ficha_vista(ficha) if ficha is not None else None,
        seguimientos=[_seguimiento_vista(item) for item in seguimientos],
    )


def actualizar_estado_derivacion(
    uow: UnitOfWork,
    *,
    establecimiento_id: str,
    derivacion_id: str,
    estado: EstadoDerivacion,
) -> DerivacionPsicosocial:
    derivacion = _derivacion(uow, establecimiento_id, derivacion_id)
    _anio_editable(uow, establecimiento_id, derivacion.anio_escolar_id)
    exigir_transicion(derivacion.estado, estado)
    derivacion.estado = estado
    uow.requiere_sesion().flush()
    return derivacion


def guardar_ficha(
    uow: UnitOfWork,
    *,
    establecimiento_id: str,
    derivacion_id: str,
    antecedentes: str,
    observaciones: str,
    plan_intervencion: str,
) -> FichaVista:
    derivacion = _derivacion(uow, establecimiento_id, derivacion_id)
    _anio_editable(uow, establecimiento_id, derivacion.anio_escolar_id)
    antecedentes_limpios = normalizar_texto_clinico(
        antecedentes, campo="antecedentes", maximo=LARGO_MAXIMO_TEXTO_FICHA
    )
    observaciones_limpias = normalizar_texto_clinico(
        observaciones, campo="observaciones", maximo=LARGO_MAXIMO_TEXTO_FICHA
    )
    plan_limpio = normalizar_texto_clinico(
        plan_intervencion,
        campo="plan de intervención",
        maximo=LARGO_MAXIMO_TEXTO_FICHA,
    )
    sesion = uow.requiere_sesion()
    ficha = sesion.scalars(
        select(FichaPsicosocial).where(
            FichaPsicosocial.derivacion_id == derivacion.id,
            FichaPsicosocial.establecimiento_id == establecimiento_id,
        )
    ).first()
    if ficha is None:
        ficha = FichaPsicosocial(
            establecimiento_id=establecimiento_id,
            anio_escolar_id=derivacion.anio_escolar_id,
            derivacion_id=derivacion.id,
            antecedentes=cifrar_campo(antecedentes_limpios),
            observaciones=cifrar_campo(observaciones_limpias),
            plan_intervencion=cifrar_campo(plan_limpio),
        )
        sesion.add(ficha)
    else:
        ficha.antecedentes = cifrar_campo(antecedentes_limpios)
        ficha.observaciones = cifrar_campo(observaciones_limpias)
        ficha.plan_intervencion = cifrar_campo(plan_limpio)
    sesion.flush()
    return _ficha_vista(ficha)


def crear_seguimiento(
    uow: UnitOfWork,
    *,
    establecimiento_id: str,
    derivacion_id: str,
    descripcion: str,
    fecha: date | None = None,
    creada_por_id: str | None = None,
) -> SeguimientoVista:
    derivacion = _derivacion(uow, establecimiento_id, derivacion_id)
    _anio_editable(uow, establecimiento_id, derivacion.anio_escolar_id)
    limpia = normalizar_texto_clinico(
        descripcion,
        campo="descripción",
        maximo=LARGO_MAXIMO_SEGUIMIENTO,
        obligatorio=True,
    )
    seguimiento = SeguimientoPsicosocial(
        establecimiento_id=establecimiento_id,
        anio_escolar_id=derivacion.anio_escolar_id,
        derivacion_id=derivacion.id,
        fecha=fecha or datetime.now(UTC).date(),
        descripcion=cifrar_campo(limpia),
        creada_por_id=creada_por_id,
    )
    uow.requiere_sesion().add(seguimiento)
    uow.requiere_sesion().flush()
    return _seguimiento_vista(seguimiento)
