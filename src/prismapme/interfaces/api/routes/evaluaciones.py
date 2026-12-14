"""Evaluaciones por habilidades y % de logro (T3.4)."""

from __future__ import annotations

from datetime import date, datetime

from fastapi import APIRouter, Depends, Request, status
from pydantic import BaseModel, Field

from prismapme.application import auditoria, evaluaciones
from prismapme.infrastructure.db.models import Estudiante, Evaluacion
from prismapme.interfaces.api.dependencias import (
    ExigirPermiso,
    UowDep,
    UsuarioDep,
    contexto_de,
)

router = APIRouter(prefix="/establecimientos", tags=["Evaluaciones"])


class EvaluacionCrear(BaseModel):
    version_id: str = Field(min_length=1)
    fecha: date | None = None


class EvaluacionSalida(BaseModel):
    id: str
    taller_id: str
    version_id: str
    fecha: date | None
    creado_en: datetime


class ResultadoCriterioEntrada(BaseModel):
    criterio_id: str = Field(min_length=1)
    nivel_id: str | None = None
    puntaje: int | None = None


class EvaluarEstudianteEntrada(BaseModel):
    estudiante_id: str = Field(min_length=1)
    resultados: list[ResultadoCriterioEntrada] = Field(default_factory=list)


class ResultadoEstudianteSalida(BaseModel):
    id: str
    estudiante_id: str
    run: str
    nombres: str
    apellidos: str
    puntaje_total: int
    puntaje_maximo: int
    porcentaje_logro: float
    creado_en: datetime


class EvaluacionDetalleSalida(BaseModel):
    id: str
    taller_id: str
    version_id: str
    fecha: date | None
    creado_en: datetime
    resultados: list[ResultadoEstudianteSalida]


def _salida_evaluacion(evaluacion: Evaluacion) -> EvaluacionSalida:
    return EvaluacionSalida(
        id=evaluacion.id,
        taller_id=evaluacion.taller_id,
        version_id=evaluacion.version_id,
        fecha=evaluacion.fecha,
        creado_en=evaluacion.creado_en,
    )


@router.post(
    "/{establecimiento_id}/talleres/{taller_id}/evaluaciones",
    response_model=EvaluacionSalida,
    status_code=status.HTTP_201_CREATED,
    summary="Crear evaluación del taller con una versión validada",
    dependencies=[Depends(ExigirPermiso("talleres.editar"))],
)
def crear_evaluacion(
    establecimiento_id: str,
    taller_id: str,
    datos: EvaluacionCrear,
    uow: UowDep,
    usuario: UsuarioDep,
    request: Request,
) -> EvaluacionSalida:
    evaluacion = evaluaciones.crear_evaluacion(
        uow,
        establecimiento_id=establecimiento_id,
        taller_id=taller_id,
        version_id=datos.version_id,
        fecha=datos.fecha,
    )
    auditoria.registrar(
        uow,
        contexto=contexto_de(request, usuario),
        accion="evaluacion.creada",
        entidad="evaluacion",
        entidad_id=evaluacion.id,
        establecimiento_id=establecimiento_id,
        anio_escolar_id=evaluacion.anio_escolar_id,
        detalle={"taller_id": taller_id, "version_id": datos.version_id},
    )
    return _salida_evaluacion(evaluacion)


@router.get(
    "/{establecimiento_id}/talleres/{taller_id}/evaluaciones",
    response_model=list[EvaluacionSalida],
    summary="Listar evaluaciones de un taller",
    dependencies=[Depends(ExigirPermiso("talleres.leer"))],
)
def listar_evaluaciones(
    establecimiento_id: str, taller_id: str, uow: UowDep
) -> list[EvaluacionSalida]:
    return [
        _salida_evaluacion(evaluacion)
        for evaluacion in evaluaciones.listar_evaluaciones(
            uow, establecimiento_id=establecimiento_id, taller_id=taller_id
        )
    ]


@router.get(
    "/{establecimiento_id}/evaluaciones/{evaluacion_id}",
    response_model=EvaluacionDetalleSalida,
    summary="Detalle de la evaluación con resultados y % de logro",
    dependencies=[Depends(ExigirPermiso("talleres.leer"))],
)
def obtener_evaluacion(
    establecimiento_id: str, evaluacion_id: str, uow: UowDep
) -> EvaluacionDetalleSalida:
    filas = evaluaciones.resultados_de(
        uow, establecimiento_id=establecimiento_id, evaluacion_id=evaluacion_id
    )
    evaluacion = uow.requiere_sesion().get(Evaluacion, evaluacion_id)
    assert evaluacion is not None
    return EvaluacionDetalleSalida(
        id=evaluacion.id,
        taller_id=evaluacion.taller_id,
        version_id=evaluacion.version_id,
        fecha=evaluacion.fecha,
        creado_en=evaluacion.creado_en,
        resultados=[
            ResultadoEstudianteSalida(
                id=resultado.id,
                estudiante_id=estudiante.id,
                run=estudiante.run,
                nombres=estudiante.nombres,
                apellidos=estudiante.apellidos,
                puntaje_total=resultado.puntaje_total,
                puntaje_maximo=resultado.puntaje_maximo,
                porcentaje_logro=resultado.porcentaje_logro,
                creado_en=resultado.creado_en,
            )
            for resultado, estudiante in filas
        ],
    )


@router.post(
    "/{establecimiento_id}/evaluaciones/{evaluacion_id}/estudiantes",
    response_model=ResultadoEstudianteSalida,
    status_code=status.HTTP_201_CREATED,
    summary="Evaluar a un estudiante y calcular su % de logro",
    description=(
        "En checklist se envía puntaje por criterio; en rúbrica se elige el nivel "
        "de cada criterio. Se deben cubrir todos los criterios de la versión."
    ),
    dependencies=[Depends(ExigirPermiso("talleres.editar"))],
)
def evaluar_estudiante(
    establecimiento_id: str,
    evaluacion_id: str,
    datos: EvaluarEstudianteEntrada,
    uow: UowDep,
    usuario: UsuarioDep,
    request: Request,
) -> ResultadoEstudianteSalida:
    resultado = evaluaciones.evaluar_estudiante(
        uow,
        establecimiento_id=establecimiento_id,
        evaluacion_id=evaluacion_id,
        estudiante_id=datos.estudiante_id,
        resultados=[
            evaluaciones.ResultadoEntrada(
                criterio_id=entrada.criterio_id,
                nivel_id=entrada.nivel_id,
                puntaje=entrada.puntaje,
            )
            for entrada in datos.resultados
        ],
    )
    estudiante = uow.requiere_sesion().get(Estudiante, resultado.estudiante_id)
    assert estudiante is not None
    auditoria.registrar(
        uow,
        contexto=contexto_de(request, usuario),
        accion="evaluacion.estudiante.registrado",
        entidad="evaluacion_estudiante",
        entidad_id=resultado.id,
        establecimiento_id=establecimiento_id,
        anio_escolar_id=resultado.anio_escolar_id,
        detalle={
            "porcentaje_logro": resultado.porcentaje_logro,
            "puntaje_total": resultado.puntaje_total,
            "puntaje_maximo": resultado.puntaje_maximo,
        },
    )
    return ResultadoEstudianteSalida(
        id=resultado.id,
        estudiante_id=estudiante.id,
        run=estudiante.run,
        nombres=estudiante.nombres,
        apellidos=estudiante.apellidos,
        puntaje_total=resultado.puntaje_total,
        puntaje_maximo=resultado.puntaje_maximo,
        porcentaje_logro=resultado.porcentaje_logro,
        creado_en=resultado.creado_en,
    )
