"""Comparativas académicas de solo lectura (T4.3)."""

from __future__ import annotations

from dataclasses import asdict

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from prismapme.application import comparativas
from prismapme.domain.academico.comparativas import Tendencia
from prismapme.domain.academico.dia import HitoDia
from prismapme.interfaces.api.dependencias import ExigirPermiso, UowDep

router = APIRouter(prefix="/establecimientos", tags=["Comparativas"])


class IndicadorValorSalida(BaseModel):
    nombre: str
    puntaje: float


class IndicadorPromedioSalida(BaseModel):
    nombre: str
    promedio: float
    cantidad: int


class DistribucionLogrosSalida(BaseModel):
    bajo: int
    medio: int
    alto: int


class HitoEstudianteSalida(BaseModel):
    hito: HitoDia
    con_resultado: bool
    puntaje_global: float | None
    indicadores: list[IndicadorValorSalida]


class TramoEstudianteSalida(BaseModel):
    desde: HitoDia
    hasta: HitoDia
    variacion: float | None
    tendencia: Tendencia


class PeriodoAcademicoSalida(BaseModel):
    periodo: str
    registros: int
    promedio_notas: float | None
    promedio_asistencia: float | None


class AcademicoEstudianteSalida(BaseModel):
    periodos: list[PeriodoAcademicoSalida]
    promedio_notas: float | None
    promedio_asistencia: float | None
    registros: int


class HabilidadesEstudianteSalida(BaseModel):
    promedio_logro: float | None
    evaluaciones: int


class ComparativaEstudianteSalida(BaseModel):
    anio_escolar_id: str
    estudiante_id: str
    run: str
    nombres: str
    apellidos: str
    curso_id: str
    curso: str
    hitos: list[HitoEstudianteSalida]
    tramos: list[TramoEstudianteSalida]
    variacion_total: float | None
    tendencia_total: Tendencia
    academico: AcademicoEstudianteSalida
    habilidades: HabilidadesEstudianteSalida


class MetricaHitoSalida(BaseModel):
    hito: HitoDia
    con_resultado: int
    promedio_global: float | None
    minimo_global: float | None
    maximo_global: float | None
    distribucion: DistribucionLogrosSalida
    indicadores: list[IndicadorPromedioSalida]


class AcademicoGrupoSalida(BaseModel):
    registros: int
    promedio_notas: float | None
    promedio_asistencia: float | None


class HabilidadesGrupoSalida(BaseModel):
    evaluaciones: int
    promedio_logro: float | None


class CursoComparativaSalida(BaseModel):
    curso_id: str
    curso: str
    nivel: str
    total_estudiantes: int
    hitos: list[MetricaHitoSalida]
    academico: AcademicoGrupoSalida
    habilidades: HabilidadesGrupoSalida


class NivelComparativaSalida(BaseModel):
    nivel: str
    cursos: list[str]
    total_estudiantes: int
    hitos: list[MetricaHitoSalida]
    academico: AcademicoGrupoSalida
    habilidades: HabilidadesGrupoSalida


@router.get(
    "/{establecimiento_id}/comparativas/estudiante/{estudiante_id}",
    response_model=ComparativaEstudianteSalida,
    summary="Comparativa del estudiante vs. sí mismo entre hitos y períodos",
    description=(
        "Evolución longitudinal del estudiante: puntajes DIA por hito con "
        "variaciones y tendencia, notas/asistencia por período de Appoderado "
        "y promedio de % de logro en evaluaciones de talleres."
    ),
    dependencies=[Depends(ExigirPermiso("academico.leer"))],
)
def comparativa_estudiante(
    establecimiento_id: str,
    estudiante_id: str,
    anio_escolar_id: str,
    uow: UowDep,
) -> ComparativaEstudianteSalida:
    resultado = comparativas.comparativa_estudiante(
        uow,
        establecimiento_id=establecimiento_id,
        anio_escolar_id=anio_escolar_id,
        estudiante_id=estudiante_id,
    )
    return ComparativaEstudianteSalida.model_validate(asdict(resultado))


@router.get(
    "/{establecimiento_id}/comparativas/cursos",
    response_model=list[CursoComparativaSalida],
    summary="Comparativa curso vs. curso del año escolar",
    description=(
        "Promedios y distribución DIA por hito, notas y asistencia de "
        "Appoderado y % de logro en talleres para cada curso del año."
    ),
    dependencies=[Depends(ExigirPermiso("academico.leer"))],
)
def comparativa_cursos(
    establecimiento_id: str,
    anio_escolar_id: str,
    uow: UowDep,
) -> list[CursoComparativaSalida]:
    return [
        CursoComparativaSalida.model_validate(asdict(resultado))
        for resultado in comparativas.comparativa_cursos(
            uow,
            establecimiento_id=establecimiento_id,
            anio_escolar_id=anio_escolar_id,
        )
    ]


@router.get(
    "/{establecimiento_id}/comparativas/niveles",
    response_model=list[NivelComparativaSalida],
    summary="Comparativa nivel/ciclo vs. nivel/ciclo del año escolar",
    description=(
        "Agrupa los cursos por nivel y compara sus promedios y distribución "
        "DIA por hito, notas y asistencia de Appoderado y % de logro en talleres."
    ),
    dependencies=[Depends(ExigirPermiso("academico.leer"))],
)
def comparativa_niveles(
    establecimiento_id: str,
    anio_escolar_id: str,
    uow: UowDep,
) -> list[NivelComparativaSalida]:
    return [
        NivelComparativaSalida.model_validate(asdict(resultado))
        for resultado in comparativas.comparativa_niveles(
            uow,
            establecimiento_id=establecimiento_id,
            anio_escolar_id=anio_escolar_id,
        )
    ]
