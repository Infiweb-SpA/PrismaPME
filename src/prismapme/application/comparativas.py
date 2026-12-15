"""Agregaciones comparativas: estudiante, cursos y niveles (T4.3)."""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Mapping, Sequence
from dataclasses import dataclass

from sqlalchemy import select

from prismapme.application import dia as app_dia
from prismapme.domain.academico.comparativas import (
    DistribucionLogros,
    Tendencia,
    calcular_tramos,
    calcular_variacion,
    clasificar_tendencia,
    distribucion_logros,
    resumir,
)
from prismapme.domain.academico.dia import HitoDia
from prismapme.errores import NoEncontrado
from prismapme.infrastructure.db.models import (
    AnioEscolar,
    Curso,
    Estudiante,
    EvaluacionEstudiante,
    RegistroAcademico,
    ResultadoDia,
    ResultadoDiaIndicador,
)
from prismapme.infrastructure.db.unit_of_work import UnitOfWork

NIVEL_SIN_DEFINIR = "Sin nivel"


@dataclass(frozen=True)
class IndicadorValor:
    nombre: str
    puntaje: float


@dataclass(frozen=True)
class IndicadorPromedio:
    nombre: str
    promedio: float
    cantidad: int


@dataclass(frozen=True)
class HitoEstudiante:
    hito: HitoDia
    con_resultado: bool
    puntaje_global: float | None
    indicadores: list[IndicadorValor]


@dataclass(frozen=True)
class TramoEstudiante:
    desde: HitoDia
    hasta: HitoDia
    variacion: float | None
    tendencia: Tendencia


@dataclass(frozen=True)
class PeriodoAcademico:
    periodo: str
    registros: int
    promedio_notas: float | None
    promedio_asistencia: float | None


@dataclass(frozen=True)
class AcademicoEstudiante:
    periodos: list[PeriodoAcademico]
    promedio_notas: float | None
    promedio_asistencia: float | None
    registros: int


@dataclass(frozen=True)
class HabilidadesEstudiante:
    promedio_logro: float | None
    evaluaciones: int


@dataclass(frozen=True)
class ComparativaEstudiante:
    anio_escolar_id: str
    estudiante_id: str
    run: str
    nombres: str
    apellidos: str
    curso_id: str
    curso: str
    hitos: list[HitoEstudiante]
    tramos: list[TramoEstudiante]
    variacion_total: float | None
    tendencia_total: Tendencia
    academico: AcademicoEstudiante
    habilidades: HabilidadesEstudiante


@dataclass(frozen=True)
class MetricaHito:
    hito: HitoDia
    con_resultado: int
    promedio_global: float | None
    minimo_global: float | None
    maximo_global: float | None
    distribucion: DistribucionLogros
    indicadores: list[IndicadorPromedio]


@dataclass(frozen=True)
class AcademicoGrupo:
    registros: int
    promedio_notas: float | None
    promedio_asistencia: float | None


@dataclass(frozen=True)
class HabilidadesGrupo:
    evaluaciones: int
    promedio_logro: float | None


@dataclass(frozen=True)
class CursoComparativa:
    curso_id: str
    curso: str
    nivel: str
    total_estudiantes: int
    hitos: list[MetricaHito]
    academico: AcademicoGrupo
    habilidades: HabilidadesGrupo


@dataclass(frozen=True)
class NivelComparativa:
    nivel: str
    cursos: list[str]
    total_estudiantes: int
    hitos: list[MetricaHito]
    academico: AcademicoGrupo
    habilidades: HabilidadesGrupo


@dataclass(frozen=True)
class _DatosAnio:
    resultados_por_estudiante: dict[str, list[ResultadoDia]]
    indicadores_por_resultado: dict[str, list[ResultadoDiaIndicador]]
    registros_por_estudiante: dict[str, list[RegistroAcademico]]
    evaluaciones_por_estudiante: dict[str, list[EvaluacionEstudiante]]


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


def _datos_anio(
    uow: UnitOfWork,
    establecimiento_id: str,
    anio_escolar_id: str,
    *,
    estudiante_id: str | None = None,
) -> _DatosAnio:
    sesion = uow.requiere_sesion()

    consulta_resultados = select(ResultadoDia).where(
        ResultadoDia.establecimiento_id == establecimiento_id,
        ResultadoDia.anio_escolar_id == anio_escolar_id,
    )
    consulta_registros = select(RegistroAcademico).where(
        RegistroAcademico.establecimiento_id == establecimiento_id,
        RegistroAcademico.anio_escolar_id == anio_escolar_id,
    )
    consulta_evaluaciones = select(EvaluacionEstudiante).where(
        EvaluacionEstudiante.establecimiento_id == establecimiento_id,
        EvaluacionEstudiante.anio_escolar_id == anio_escolar_id,
    )
    if estudiante_id is not None:
        consulta_resultados = consulta_resultados.where(
            ResultadoDia.estudiante_id == estudiante_id
        )
        consulta_registros = consulta_registros.where(
            RegistroAcademico.estudiante_id == estudiante_id
        )
        consulta_evaluaciones = consulta_evaluaciones.where(
            EvaluacionEstudiante.estudiante_id == estudiante_id
        )

    resultados = list(sesion.scalars(consulta_resultados))
    indicadores = app_dia.indicadores_de(uow, [fila.id for fila in resultados])
    registros = list(
        sesion.scalars(
            consulta_registros.order_by(
                RegistroAcademico.creado_en, RegistroAcademico.id
            )
        )
    )
    evaluaciones = list(
        sesion.scalars(
            consulta_evaluaciones.order_by(
                EvaluacionEstudiante.creado_en, EvaluacionEstudiante.id
            )
        )
    )

    resultados_por_estudiante: dict[str, list[ResultadoDia]] = defaultdict(list)
    for resultado in resultados:
        resultados_por_estudiante[resultado.estudiante_id].append(resultado)
    registros_por_estudiante: dict[str, list[RegistroAcademico]] = defaultdict(list)
    for registro in registros:
        registros_por_estudiante[registro.estudiante_id].append(registro)
    evaluaciones_por_estudiante: dict[str, list[EvaluacionEstudiante]] = (
        defaultdict(list)
    )
    for evaluacion in evaluaciones:
        evaluaciones_por_estudiante[evaluacion.estudiante_id].append(evaluacion)

    return _DatosAnio(
        resultados_por_estudiante=dict(resultados_por_estudiante),
        indicadores_por_resultado=indicadores,
        registros_por_estudiante=dict(registros_por_estudiante),
        evaluaciones_por_estudiante=dict(evaluaciones_por_estudiante),
    )


def _metricas_hito(
    resultados: Sequence[ResultadoDia],
    indicadores_por_resultado: Mapping[str, list[ResultadoDiaIndicador]],
) -> list[MetricaHito]:
    metricas: list[MetricaHito] = []
    for hito in HitoDia:
        del_hito = [fila for fila in resultados if fila.hito == hito]
        globales = [
            fila.puntaje_global
            for fila in del_hito
            if fila.puntaje_global is not None
        ]
        resumen = resumir(globales)
        por_nombre: dict[str, list[float]] = defaultdict(list)
        for fila in del_hito:
            for indicador in indicadores_por_resultado.get(fila.id, []):
                por_nombre[indicador.nombre].append(indicador.puntaje)
        promedios_indicadores: list[IndicadorPromedio] = []
        for nombre in sorted(por_nombre, key=str.casefold):
            resumen_indicador = resumir(por_nombre[nombre])
            if resumen_indicador.promedio is not None:
                promedios_indicadores.append(
                    IndicadorPromedio(
                        nombre=nombre,
                        promedio=resumen_indicador.promedio,
                        cantidad=resumen_indicador.cantidad,
                    )
                )
        metricas.append(
            MetricaHito(
                hito=hito,
                con_resultado=len(del_hito),
                promedio_global=resumen.promedio,
                minimo_global=resumen.minimo,
                maximo_global=resumen.maximo,
                distribucion=distribucion_logros(globales),
                indicadores=promedios_indicadores,
            )
        )
    return metricas


def _metricas_grupo(
    estudiante_ids: Sequence[str], datos: _DatosAnio
) -> tuple[list[MetricaHito], AcademicoGrupo, HabilidadesGrupo]:
    resultados = [
        resultado
        for estudiante_id in estudiante_ids
        for resultado in datos.resultados_por_estudiante.get(estudiante_id, [])
    ]
    registros = [
        registro
        for estudiante_id in estudiante_ids
        for registro in datos.registros_por_estudiante.get(estudiante_id, [])
    ]
    evaluaciones = [
        evaluacion
        for estudiante_id in estudiante_ids
        for evaluacion in datos.evaluaciones_por_estudiante.get(estudiante_id, [])
    ]
    notas = [fila.nota for fila in registros if fila.nota is not None]
    asistencias = [
        fila.asistencia for fila in registros if fila.asistencia is not None
    ]
    porcentajes = [fila.porcentaje_logro for fila in evaluaciones]

    hitos = _metricas_hito(resultados, datos.indicadores_por_resultado)
    academico = AcademicoGrupo(
        registros=len(registros),
        promedio_notas=resumir(notas).promedio,
        promedio_asistencia=resumir(asistencias).promedio,
    )
    habilidades = HabilidadesGrupo(
        evaluaciones=len(evaluaciones),
        promedio_logro=resumir(porcentajes).promedio,
    )
    return hitos, academico, habilidades


def comparativa_estudiante(
    uow: UnitOfWork,
    *,
    establecimiento_id: str,
    anio_escolar_id: str,
    estudiante_id: str,
) -> ComparativaEstudiante:
    anio = _anio(uow, establecimiento_id, anio_escolar_id)
    fila = uow.requiere_sesion().execute(
        select(Estudiante, Curso)
        .join(Curso, Estudiante.curso_id == Curso.id)
        .where(
            Estudiante.id == estudiante_id,
            Estudiante.establecimiento_id == establecimiento_id,
            Estudiante.anio_escolar_id == anio.id,
            Curso.establecimiento_id == establecimiento_id,
        )
    ).first()
    if fila is None:
        raise NoEncontrado("El estudiante no existe en el año escolar indicado.")
    estudiante, curso = fila

    datos = _datos_anio(
        uow,
        establecimiento_id,
        anio.id,
        estudiante_id=estudiante.id,
    )
    resultados = datos.resultados_por_estudiante.get(estudiante.id, [])
    hitos: list[HitoEstudiante] = []
    for hito in HitoDia:
        resultado = next(
            (fila_resultado for fila_resultado in resultados if fila_resultado.hito == hito),
            None,
        )
        if resultado is None:
            hitos.append(
                HitoEstudiante(
                    hito=hito,
                    con_resultado=False,
                    puntaje_global=None,
                    indicadores=[],
                )
            )
            continue
        hitos.append(
            HitoEstudiante(
                hito=hito,
                con_resultado=True,
                puntaje_global=resultado.puntaje_global,
                indicadores=[
                    IndicadorValor(nombre=indicador.nombre, puntaje=indicador.puntaje)
                    for indicador in datos.indicadores_por_resultado.get(
                        resultado.id, []
                    )
                ],
            )
        )

    por_hito: dict[HitoDia, float | None] = {
        item.hito: item.puntaje_global for item in hitos
    }
    tramos = [
        TramoEstudiante(
            desde=tramo.desde,
            hasta=tramo.hasta,
            variacion=tramo.variacion,
            tendencia=tramo.tendencia,
        )
        for tramo in calcular_tramos(por_hito)
    ]
    variacion_total = calcular_variacion(
        por_hito.get(HitoDia.INICIAL), por_hito.get(HitoDia.FINAL)
    )

    registros = datos.registros_por_estudiante.get(estudiante.id, [])
    por_periodo: dict[str, list[RegistroAcademico]] = {}
    for registro in registros:
        por_periodo.setdefault(registro.periodo, []).append(registro)
    periodos = [
        PeriodoAcademico(
            periodo=periodo,
            registros=len(lista),
            promedio_notas=resumir(
                [fila.nota for fila in lista if fila.nota is not None]
            ).promedio,
            promedio_asistencia=resumir(
                [fila.asistencia for fila in lista if fila.asistencia is not None]
            ).promedio,
        )
        for periodo, lista in por_periodo.items()
    ]
    academico = AcademicoEstudiante(
        periodos=periodos,
        promedio_notas=resumir(
            [fila.nota for fila in registros if fila.nota is not None]
        ).promedio,
        promedio_asistencia=resumir(
            [fila.asistencia for fila in registros if fila.asistencia is not None]
        ).promedio,
        registros=len(registros),
    )

    evaluaciones = datos.evaluaciones_por_estudiante.get(estudiante.id, [])
    habilidades = HabilidadesEstudiante(
        promedio_logro=resumir(
            [fila.porcentaje_logro for fila in evaluaciones]
        ).promedio,
        evaluaciones=len(evaluaciones),
    )

    return ComparativaEstudiante(
        anio_escolar_id=anio.id,
        estudiante_id=estudiante.id,
        run=estudiante.run,
        nombres=estudiante.nombres,
        apellidos=estudiante.apellidos,
        curso_id=curso.id,
        curso=curso.nombre,
        hitos=hitos,
        tramos=tramos,
        variacion_total=variacion_total,
        tendencia_total=clasificar_tendencia(variacion_total),
        academico=academico,
        habilidades=habilidades,
    )


def _cursos_y_estudiantes(
    uow: UnitOfWork, establecimiento_id: str, anio_escolar_id: str
) -> tuple[list[Curso], list[Estudiante]]:
    sesion = uow.requiere_sesion()
    cursos = list(
        sesion.scalars(
            select(Curso)
            .where(
                Curso.establecimiento_id == establecimiento_id,
                Curso.anio_escolar_id == anio_escolar_id,
            )
            .order_by(Curso.nombre)
        )
    )
    estudiantes = list(
        sesion.scalars(
            select(Estudiante).where(
                Estudiante.establecimiento_id == establecimiento_id,
                Estudiante.anio_escolar_id == anio_escolar_id,
            )
        )
    )
    return cursos, estudiantes


def comparativa_cursos(
    uow: UnitOfWork, *, establecimiento_id: str, anio_escolar_id: str
) -> list[CursoComparativa]:
    anio = _anio(uow, establecimiento_id, anio_escolar_id)
    cursos, estudiantes = _cursos_y_estudiantes(uow, establecimiento_id, anio.id)
    datos = _datos_anio(uow, establecimiento_id, anio.id)

    estudiantes_por_curso: dict[str, list[str]] = defaultdict(list)
    for estudiante in estudiantes:
        estudiantes_por_curso[estudiante.curso_id].append(estudiante.id)

    resultado: list[CursoComparativa] = []
    for curso in cursos:
        ids = estudiantes_por_curso.get(curso.id, [])
        hitos, academico, habilidades = _metricas_grupo(ids, datos)
        resultado.append(
            CursoComparativa(
                curso_id=curso.id,
                curso=curso.nombre,
                nivel=curso.nivel,
                total_estudiantes=len(ids),
                hitos=hitos,
                academico=academico,
                habilidades=habilidades,
            )
        )
    return resultado


def comparativa_niveles(
    uow: UnitOfWork, *, establecimiento_id: str, anio_escolar_id: str
) -> list[NivelComparativa]:
    anio = _anio(uow, establecimiento_id, anio_escolar_id)
    cursos, estudiantes = _cursos_y_estudiantes(uow, establecimiento_id, anio.id)
    datos = _datos_anio(uow, establecimiento_id, anio.id)

    estudiantes_por_curso: dict[str, list[str]] = defaultdict(list)
    for estudiante in estudiantes:
        estudiantes_por_curso[estudiante.curso_id].append(estudiante.id)

    cursos_por_nivel: dict[str, list[Curso]] = defaultdict(list)
    for curso in cursos:
        nivel = curso.nivel.strip() or NIVEL_SIN_DEFINIR
        cursos_por_nivel[nivel].append(curso)

    resultado: list[NivelComparativa] = []
    for nivel in sorted(cursos_por_nivel, key=str.casefold):
        cursos_del_nivel = cursos_por_nivel[nivel]
        ids = [
            estudiante_id
            for curso in cursos_del_nivel
            for estudiante_id in estudiantes_por_curso.get(curso.id, [])
        ]
        hitos, academico, habilidades = _metricas_grupo(ids, datos)
        resultado.append(
            NivelComparativa(
                nivel=nivel,
                cursos=[curso.nombre for curso in cursos_del_nivel],
                total_estudiantes=len(ids),
                hitos=hitos,
                academico=academico,
                habilidades=habilidades,
            )
        )
    return resultado
