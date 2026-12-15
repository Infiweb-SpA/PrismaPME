"""Hitos anuales DIA: resultados por estudiante y resumen por curso (T4.2)."""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Sequence
from dataclasses import dataclass

from sqlalchemy import delete, func, select

from prismapme.domain.academico.dia import (
    HitoDia,
    normalizar_indicadores,
    validar_contenido,
    validar_puntaje,
)
from prismapme.domain.nucleo.reglas import exigir_editable
from prismapme.errores import Conflicto, NoEncontrado
from prismapme.infrastructure.db.models import (
    AnioEscolar,
    Curso,
    Estudiante,
    ResultadoDia,
    ResultadoDiaIndicador,
)
from prismapme.infrastructure.db.repository import RepositorioBase
from prismapme.infrastructure.db.unit_of_work import Alcance, UnitOfWork


@dataclass(frozen=True)
class IndicadorEntrada:
    nombre: str
    puntaje: float


@dataclass(frozen=True)
class ResumenCursoDia:
    curso_id: str
    curso: str
    total_estudiantes: int
    con_resultado: int
    promedio_global: float | None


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


def _resultado(
    uow: UnitOfWork, establecimiento_id: str, resultado_id: str
) -> ResultadoDia:
    resultado = RepositorioBase(
        ResultadoDia, uow.requiere_sesion(), Alcance(establecimiento_id)
    ).obtener(resultado_id)
    if resultado is None:
        raise NoEncontrado("El resultado DIA no existe en este establecimiento.")
    return resultado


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


def indicadores_de(
    uow: UnitOfWork, resultado_ids: Sequence[str]
) -> dict[str, list[ResultadoDiaIndicador]]:
    """Devuelve los indicadores agrupados por resultado, ordenados por nombre."""
    if not resultado_ids:
        return {}
    filas = uow.requiere_sesion().scalars(
        select(ResultadoDiaIndicador)
        .where(ResultadoDiaIndicador.resultado_dia_id.in_(resultado_ids))
        .order_by(ResultadoDiaIndicador.nombre)
    )
    agrupados: dict[str, list[ResultadoDiaIndicador]] = defaultdict(list)
    for fila in filas:
        agrupados[fila.resultado_dia_id].append(fila)
    return dict(agrupados)


def _agregar_indicadores(
    uow: UnitOfWork,
    *,
    establecimiento_id: str,
    anio_escolar_id: str,
    resultado_dia_id: str,
    indicadores: Sequence[tuple[str, float]],
) -> None:
    sesion = uow.requiere_sesion()
    for nombre, puntaje in indicadores:
        sesion.add(
            ResultadoDiaIndicador(
                establecimiento_id=establecimiento_id,
                anio_escolar_id=anio_escolar_id,
                resultado_dia_id=resultado_dia_id,
                nombre=nombre,
                puntaje=puntaje,
            )
        )
    sesion.flush()


def crear_resultado(
    uow: UnitOfWork,
    *,
    establecimiento_id: str,
    anio_escolar_id: str,
    estudiante_id: str,
    hito: HitoDia,
    puntaje_global: float | None = None,
    indicadores: Sequence[IndicadorEntrada] = (),
) -> ResultadoDia:
    anio = _anio(uow, establecimiento_id, anio_escolar_id)
    exigir_editable(anio.estado)
    estudiante = _estudiante_del_anio(
        uow, establecimiento_id, anio.id, estudiante_id
    )

    puntaje = validar_puntaje(puntaje_global, campo="puntaje_global")
    normalizados = normalizar_indicadores(
        [(indicador.nombre, indicador.puntaje) for indicador in indicadores]
    )
    validar_contenido(puntaje_global=puntaje, indicadores=normalizados)

    sesion = uow.requiere_sesion()
    repetido = sesion.scalars(
        select(ResultadoDia).where(
            ResultadoDia.establecimiento_id == establecimiento_id,
            ResultadoDia.anio_escolar_id == anio.id,
            ResultadoDia.estudiante_id == estudiante.id,
            ResultadoDia.hito == hito,
        )
    ).first()
    if repetido is not None:
        raise Conflicto(
            "El estudiante ya tiene un resultado DIA en este hito y año."
        )

    resultado = ResultadoDia(
        establecimiento_id=establecimiento_id,
        anio_escolar_id=anio.id,
        estudiante_id=estudiante.id,
        hito=hito,
        puntaje_global=puntaje,
    )
    sesion.add(resultado)
    sesion.flush()
    _agregar_indicadores(
        uow,
        establecimiento_id=establecimiento_id,
        anio_escolar_id=anio.id,
        resultado_dia_id=resultado.id,
        indicadores=normalizados,
    )
    return resultado


def obtener_resultado(
    uow: UnitOfWork, *, establecimiento_id: str, resultado_id: str
) -> ResultadoDia:
    return _resultado(uow, establecimiento_id, resultado_id)


def detalle_resultado(
    uow: UnitOfWork, *, establecimiento_id: str, resultado_id: str
) -> tuple[ResultadoDia, Estudiante, Curso]:
    resultado = _resultado(uow, establecimiento_id, resultado_id)
    fila = uow.requiere_sesion().execute(
        select(Estudiante, Curso)
        .join(Curso, Estudiante.curso_id == Curso.id)
        .where(
            Estudiante.id == resultado.estudiante_id,
            Estudiante.establecimiento_id == establecimiento_id,
            Curso.establecimiento_id == establecimiento_id,
        )
    ).first()
    assert fila is not None
    return resultado, fila[0], fila[1]


def actualizar_resultado(
    uow: UnitOfWork,
    *,
    establecimiento_id: str,
    resultado_id: str,
    cambiar_puntaje_global: bool = False,
    puntaje_global: float | None = None,
    indicadores: Sequence[IndicadorEntrada] | None = None,
) -> ResultadoDia:
    resultado = _resultado(uow, establecimiento_id, resultado_id)
    anio = _anio(uow, establecimiento_id, resultado.anio_escolar_id)
    exigir_editable(anio.estado)
    sesion = uow.requiere_sesion()

    actuales = indicadores_de(uow, [resultado.id]).get(resultado.id, [])
    if cambiar_puntaje_global:
        nuevo_global = validar_puntaje(puntaje_global, campo="puntaje_global")
    else:
        nuevo_global = resultado.puntaje_global

    if indicadores is None:
        nuevos = [(fila.nombre, fila.puntaje) for fila in actuales]
    else:
        nuevos = normalizar_indicadores(
            [(indicador.nombre, indicador.puntaje) for indicador in indicadores]
        )
    validar_contenido(puntaje_global=nuevo_global, indicadores=nuevos)

    if indicadores is not None:
        sesion.execute(
            delete(ResultadoDiaIndicador).where(
                ResultadoDiaIndicador.resultado_dia_id == resultado.id
            )
        )
        sesion.flush()
        _agregar_indicadores(
            uow,
            establecimiento_id=establecimiento_id,
            anio_escolar_id=resultado.anio_escolar_id,
            resultado_dia_id=resultado.id,
            indicadores=nuevos,
        )

    resultado.puntaje_global = nuevo_global
    sesion.flush()
    return resultado


def eliminar_resultado(
    uow: UnitOfWork, *, establecimiento_id: str, resultado_id: str
) -> ResultadoDia:
    resultado = _resultado(uow, establecimiento_id, resultado_id)
    anio = _anio(uow, establecimiento_id, resultado.anio_escolar_id)
    exigir_editable(anio.estado)

    sesion = uow.requiere_sesion()
    sesion.execute(
        delete(ResultadoDiaIndicador).where(
            ResultadoDiaIndicador.resultado_dia_id == resultado.id
        )
    )
    sesion.delete(resultado)
    sesion.flush()
    return resultado


def listar_resultados(
    uow: UnitOfWork,
    *,
    establecimiento_id: str,
    anio_escolar_id: str,
    hito: HitoDia | None = None,
    curso_id: str | None = None,
    estudiante_id: str | None = None,
) -> list[tuple[ResultadoDia, Estudiante, Curso]]:
    anio = _anio(uow, establecimiento_id, anio_escolar_id)
    sentencia = (
        select(ResultadoDia, Estudiante, Curso)
        .join(Estudiante, ResultadoDia.estudiante_id == Estudiante.id)
        .join(Curso, Estudiante.curso_id == Curso.id)
        .where(
            ResultadoDia.establecimiento_id == establecimiento_id,
            ResultadoDia.anio_escolar_id == anio.id,
        )
    )
    if hito is not None:
        sentencia = sentencia.where(ResultadoDia.hito == hito)
    if curso_id is not None:
        sentencia = sentencia.where(Estudiante.curso_id == curso_id)
    if estudiante_id is not None:
        sentencia = sentencia.where(ResultadoDia.estudiante_id == estudiante_id)
    filas = uow.requiere_sesion().execute(
        sentencia.order_by(Curso.nombre, Estudiante.apellidos, Estudiante.nombres)
    ).all()
    return [(fila[0], fila[1], fila[2]) for fila in filas]


def resumen_por_curso(
    uow: UnitOfWork,
    *,
    establecimiento_id: str,
    anio_escolar_id: str,
    hito: HitoDia,
) -> list[ResumenCursoDia]:
    anio = _anio(uow, establecimiento_id, anio_escolar_id)
    sesion = uow.requiere_sesion()

    cursos = list(
        sesion.scalars(
            select(Curso)
            .where(
                Curso.establecimiento_id == establecimiento_id,
                Curso.anio_escolar_id == anio.id,
            )
            .order_by(Curso.nombre)
        )
    )
    conteo_estudiantes = dict(
        sesion.execute(
            select(Estudiante.curso_id, func.count(Estudiante.id))
            .where(
                Estudiante.establecimiento_id == establecimiento_id,
                Estudiante.anio_escolar_id == anio.id,
            )
            .group_by(Estudiante.curso_id)
        ).all()
    )
    filas = sesion.execute(
        select(ResultadoDia, Estudiante.curso_id)
        .join(Estudiante, ResultadoDia.estudiante_id == Estudiante.id)
        .where(
            ResultadoDia.establecimiento_id == establecimiento_id,
            ResultadoDia.anio_escolar_id == anio.id,
            ResultadoDia.hito == hito,
        )
    ).all()
    por_curso: dict[str, list[ResultadoDia]] = defaultdict(list)
    for resultado, curso_id in filas:
        por_curso[curso_id].append(resultado)

    resumen: list[ResumenCursoDia] = []
    for curso in cursos:
        resultados = por_curso.get(curso.id, [])
        globales = [
            resultado.puntaje_global
            for resultado in resultados
            if resultado.puntaje_global is not None
        ]
        promedio = round(sum(globales) / len(globales), 2) if globales else None
        resumen.append(
            ResumenCursoDia(
                curso_id=curso.id,
                curso=curso.nombre,
                total_estudiantes=int(conteo_estudiantes.get(curso.id, 0)),
                con_resultado=len(resultados),
                promedio_global=promedio,
            )
        )
    return resumen
