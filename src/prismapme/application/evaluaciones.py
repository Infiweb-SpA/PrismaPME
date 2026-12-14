"""Evaluación por habilidades con cálculo de % de logro (T3.4)."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date
from typing import TypeVar

from sqlalchemy import select

from prismapme.domain.nucleo.reglas import exigir_editable
from prismapme.domain.talleres.evaluacion import calcular_porcentaje_logro
from prismapme.domain.talleres.instrumentos import EstadoVersion, TipoInstrumento
from prismapme.errores import Conflicto, DatosInvalidos, NoEncontrado
from prismapme.infrastructure.db.base import Base
from prismapme.infrastructure.db.models import (
    AnioEscolar,
    CriterioInstrumento,
    Estudiante,
    Evaluacion,
    EvaluacionEstudiante,
    Instrumento,
    InstrumentoVersion,
    NivelCriterio,
    ResultadoCriterio,
    Taller,
)
from prismapme.infrastructure.db.repository import RepositorioBase
from prismapme.infrastructure.db.unit_of_work import Alcance, UnitOfWork

ModeloT = TypeVar("ModeloT", bound=Base)


@dataclass(frozen=True)
class ResultadoEntrada:
    criterio_id: str
    nivel_id: str | None = None
    puntaje: int | None = None


def _anio_editable(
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
    exigir_editable(anio.estado)
    return anio


def _repositorio(
    uow: UnitOfWork, modelo: type[ModeloT], establecimiento_id: str
) -> RepositorioBase[ModeloT]:
    return RepositorioBase(modelo, uow.requiere_sesion(), Alcance(establecimiento_id))


def _taller(uow: UnitOfWork, establecimiento_id: str, taller_id: str) -> Taller:
    taller = _repositorio(uow, Taller, establecimiento_id).obtener(taller_id)
    if taller is None:
        raise NoEncontrado("El taller no existe en este establecimiento.")
    return taller


def _evaluacion(
    uow: UnitOfWork, establecimiento_id: str, evaluacion_id: str
) -> Evaluacion:
    evaluacion = _repositorio(uow, Evaluacion, establecimiento_id).obtener(
        evaluacion_id
    )
    if evaluacion is None:
        raise NoEncontrado("La evaluación no existe en este establecimiento.")
    return evaluacion


def _version_del_taller(
    uow: UnitOfWork, establecimiento_id: str, taller_id: str, version_id: str
) -> tuple[InstrumentoVersion, Instrumento]:
    fila = uow.requiere_sesion().execute(
        select(InstrumentoVersion, Instrumento)
        .join(Instrumento, InstrumentoVersion.instrumento_id == Instrumento.id)
        .where(
            InstrumentoVersion.id == version_id,
            Instrumento.establecimiento_id == establecimiento_id,
            Instrumento.taller_id == taller_id,
        )
    ).first()
    if fila is None:
        raise NoEncontrado("La versión no existe en este taller.")
    return fila[0], fila[1]


def _criterios_de(
    uow: UnitOfWork, version_id: str
) -> list[tuple[CriterioInstrumento, dict[str, NivelCriterio]]]:
    sesion = uow.requiere_sesion()
    criterios = list(
        sesion.scalars(
            select(CriterioInstrumento)
            .where(CriterioInstrumento.version_id == version_id)
            .order_by(CriterioInstrumento.orden)
        )
    )
    resultado: list[tuple[CriterioInstrumento, dict[str, NivelCriterio]]] = []
    for criterio in criterios:
        niveles = {
            nivel.id: nivel
            for nivel in sesion.scalars(
                select(NivelCriterio).where(NivelCriterio.criterio_id == criterio.id)
            )
        }
        resultado.append((criterio, niveles))
    return resultado


def crear_evaluacion(
    uow: UnitOfWork,
    *,
    establecimiento_id: str,
    taller_id: str,
    version_id: str,
    fecha: date | None = None,
) -> Evaluacion:
    taller = _taller(uow, establecimiento_id, taller_id)
    _anio_editable(uow, establecimiento_id, taller.anio_escolar_id)
    version, _ = _version_del_taller(uow, establecimiento_id, taller.id, version_id)
    if version.estado is not EstadoVersion.VALIDADO:
        raise Conflicto(
            "Solo se puede evaluar con una versión VALIDADA del instrumento."
        )

    repositorio = _repositorio(uow, Evaluacion, establecimiento_id)
    if repositorio.filtrar(taller_id=taller.id, version_id=version.id):
        raise Conflicto("El taller ya tiene una evaluación con esta versión.")

    return repositorio.agregar(
        Evaluacion(
            anio_escolar_id=taller.anio_escolar_id,
            taller_id=taller.id,
            version_id=version.id,
            fecha=fecha,
        )
    )


def listar_evaluaciones(
    uow: UnitOfWork, *, establecimiento_id: str, taller_id: str
) -> list[Evaluacion]:
    taller = _taller(uow, establecimiento_id, taller_id)
    return list(
        uow.requiere_sesion().scalars(
            select(Evaluacion)
            .where(
                Evaluacion.establecimiento_id == establecimiento_id,
                Evaluacion.taller_id == taller.id,
            )
            .order_by(Evaluacion.creado_en)
        )
    )


def evaluar_estudiante(
    uow: UnitOfWork,
    *,
    establecimiento_id: str,
    evaluacion_id: str,
    estudiante_id: str,
    resultados: Sequence[ResultadoEntrada],
) -> EvaluacionEstudiante:
    evaluacion = _evaluacion(uow, establecimiento_id, evaluacion_id)
    _anio_editable(uow, establecimiento_id, evaluacion.anio_escolar_id)
    version, instrumento = _version_del_taller(
        uow, establecimiento_id, evaluacion.taller_id, evaluacion.version_id
    )
    if version.estado is not EstadoVersion.VALIDADO:
        raise Conflicto(
            "Solo se puede evaluar con una versión VALIDADA del instrumento."
        )

    sesion = uow.requiere_sesion()
    estudiante = sesion.scalars(
        select(Estudiante).where(
            Estudiante.id == estudiante_id,
            Estudiante.establecimiento_id == establecimiento_id,
            Estudiante.anio_escolar_id == evaluacion.anio_escolar_id,
        )
    ).first()
    if estudiante is None:
        raise NoEncontrado("El estudiante no existe en el año de la evaluación.")

    ya_evaluado = sesion.scalars(
        select(EvaluacionEstudiante).where(
            EvaluacionEstudiante.evaluacion_id == evaluacion.id,
            EvaluacionEstudiante.estudiante_id == estudiante.id,
        )
    ).first()
    if ya_evaluado is not None:
        raise Conflicto("El estudiante ya fue evaluado en esta evaluación.")

    criterios = _criterios_de(uow, version.id)
    if not criterios:
        raise Conflicto("La versión evaluada no tiene criterios.")

    por_criterio: dict[str, ResultadoEntrada] = {}
    for entrada in resultados:
        if entrada.criterio_id in por_criterio:
            raise DatosInvalidos("Criterio repetido en los resultados.")
        por_criterio[entrada.criterio_id] = entrada

    ids_criterios = {criterio.id for criterio, _ in criterios}
    if set(por_criterio) != ids_criterios:
        desconocidos = set(por_criterio) - ids_criterios
        if desconocidos:
            raise DatosInvalidos("Hay resultados de criterios que no son de la versión.")
        raise DatosInvalidos("Faltan criterios por evaluar.")

    puntaje_total = 0
    puntaje_maximo = 0
    calculados: list[tuple[CriterioInstrumento, NivelCriterio | None, int]] = []
    for criterio, niveles in criterios:
        entrada = por_criterio[criterio.id]
        puntaje_maximo += criterio.puntaje_maximo
        if instrumento.tipo is TipoInstrumento.RUBRICA:
            if entrada.nivel_id is None:
                raise DatosInvalidos(
                    f"El criterio '{criterio.nombre}' requiere un nivel."
                )
            nivel = niveles.get(entrada.nivel_id)
            if nivel is None:
                raise DatosInvalidos(
                    f"El nivel indicado no pertenece al criterio '{criterio.nombre}'."
                )
            puntaje = nivel.puntaje
            calculados.append((criterio, nivel, puntaje))
        else:
            if entrada.nivel_id is not None:
                raise DatosInvalidos(
                    f"El criterio '{criterio.nombre}' es de checklist y no usa niveles."
                )
            if entrada.puntaje is None:
                raise DatosInvalidos(
                    f"Indica el puntaje del criterio '{criterio.nombre}'."
                )
            if entrada.puntaje < 0 or entrada.puntaje > criterio.puntaje_maximo:
                raise DatosInvalidos(
                    f"El puntaje de '{criterio.nombre}' debe estar entre 0 y "
                    f"{criterio.puntaje_maximo}."
                )
            puntaje = entrada.puntaje
            calculados.append((criterio, None, puntaje))
        puntaje_total += puntaje

    porcentaje = calcular_porcentaje_logro(puntaje_total, puntaje_maximo)
    resultado_estudiante = EvaluacionEstudiante(
        establecimiento_id=establecimiento_id,
        anio_escolar_id=evaluacion.anio_escolar_id,
        evaluacion_id=evaluacion.id,
        estudiante_id=estudiante.id,
        puntaje_total=puntaje_total,
        puntaje_maximo=puntaje_maximo,
        porcentaje_logro=porcentaje,
    )
    sesion.add(resultado_estudiante)
    sesion.flush()

    for criterio, nivel, puntaje in calculados:
        sesion.add(
            ResultadoCriterio(
                establecimiento_id=establecimiento_id,
                anio_escolar_id=evaluacion.anio_escolar_id,
                evaluacion_estudiante_id=resultado_estudiante.id,
                criterio_id=criterio.id,
                nivel_id=nivel.id if nivel is not None else None,
                puntaje=puntaje,
            )
        )
    sesion.flush()
    return resultado_estudiante


def resultados_de(
    uow: UnitOfWork, *, establecimiento_id: str, evaluacion_id: str
) -> list[tuple[EvaluacionEstudiante, Estudiante]]:
    evaluacion = _evaluacion(uow, establecimiento_id, evaluacion_id)
    filas = uow.requiere_sesion().execute(
        select(EvaluacionEstudiante, Estudiante)
        .join(Estudiante, EvaluacionEstudiante.estudiante_id == Estudiante.id)
        .where(EvaluacionEstudiante.evaluacion_id == evaluacion.id)
        .order_by(Estudiante.apellidos, Estudiante.nombres)
    ).all()
    return [(fila[0], fila[1]) for fila in filas]
