"""Hitos anuales DIA: resultados por estudiante y resumen por curso (T4.2)."""

from __future__ import annotations

from datetime import datetime

from fastapi import APIRouter, Depends, Request, status
from pydantic import BaseModel, Field

from prismapme.application import auditoria, dia
from prismapme.domain.academico.dia import HitoDia
from prismapme.infrastructure.db.models import (
    Curso,
    Estudiante,
    ResultadoDia,
    ResultadoDiaIndicador,
)
from prismapme.infrastructure.db.unit_of_work import UnitOfWork
from prismapme.interfaces.api.dependencias import (
    ExigirPermiso,
    UowDep,
    UsuarioDep,
    contexto_de,
)

router = APIRouter(prefix="/establecimientos", tags=["DIA"])


class IndicadorDiaEntrada(BaseModel):
    nombre: str = Field(min_length=1, max_length=120)
    puntaje: float = Field(ge=0, le=100)


class ResultadoDiaCrear(BaseModel):
    anio_escolar_id: str = Field(min_length=1)
    estudiante_id: str = Field(min_length=1)
    hito: HitoDia
    puntaje_global: float | None = Field(default=None, ge=0, le=100)
    indicadores: list[IndicadorDiaEntrada] = Field(default_factory=list)


class ResultadoDiaActualizar(BaseModel):
    puntaje_global: float | None = Field(default=None, ge=0, le=100)
    indicadores: list[IndicadorDiaEntrada] | None = None


class IndicadorDiaSalida(BaseModel):
    id: str
    nombre: str
    puntaje: float


class ResultadoDiaSalida(BaseModel):
    id: str
    anio_escolar_id: str
    hito: HitoDia
    estudiante_id: str
    run: str
    nombres: str
    apellidos: str
    curso_id: str
    curso: str
    puntaje_global: float | None
    indicadores: list[IndicadorDiaSalida]
    creado_en: datetime
    actualizado_en: datetime


class ResumenCursoDiaSalida(BaseModel):
    curso_id: str
    curso: str
    total_estudiantes: int
    con_resultado: int
    promedio_global: float | None


def _salida_indicador(indicador: ResultadoDiaIndicador) -> IndicadorDiaSalida:
    return IndicadorDiaSalida(
        id=indicador.id, nombre=indicador.nombre, puntaje=indicador.puntaje
    )


def _salida(
    resultado: ResultadoDia,
    estudiante: Estudiante,
    curso: Curso,
    indicadores: list[ResultadoDiaIndicador],
) -> ResultadoDiaSalida:
    return ResultadoDiaSalida(
        id=resultado.id,
        anio_escolar_id=resultado.anio_escolar_id,
        hito=resultado.hito,
        estudiante_id=estudiante.id,
        run=estudiante.run,
        nombres=estudiante.nombres,
        apellidos=estudiante.apellidos,
        curso_id=curso.id,
        curso=curso.nombre,
        puntaje_global=resultado.puntaje_global,
        indicadores=[_salida_indicador(fila) for fila in indicadores],
        creado_en=resultado.creado_en,
        actualizado_en=resultado.actualizado_en,
    )


def _detalle(
    uow: UnitOfWork, establecimiento_id: str, resultado_id: str
) -> ResultadoDiaSalida:
    resultado, estudiante, curso = dia.detalle_resultado(
        uow, establecimiento_id=establecimiento_id, resultado_id=resultado_id
    )
    indicadores = dia.indicadores_de(uow, [resultado.id]).get(resultado.id, [])
    return _salida(resultado, estudiante, curso, indicadores)


@router.post(
    "/{establecimiento_id}/resultados-dia",
    response_model=ResultadoDiaSalida,
    status_code=status.HTTP_201_CREATED,
    summary="Registrar resultado DIA de un estudiante en un hito",
    description=(
        "Un estudiante tiene un solo resultado por hito y año. Se envía un "
        "puntaje global, puntajes por indicador o ambos (escala 0 a 100)."
    ),
    dependencies=[Depends(ExigirPermiso("academico.editar"))],
)
def crear_resultado(
    establecimiento_id: str,
    datos: ResultadoDiaCrear,
    uow: UowDep,
    usuario: UsuarioDep,
    request: Request,
) -> ResultadoDiaSalida:
    resultado = dia.crear_resultado(
        uow,
        establecimiento_id=establecimiento_id,
        anio_escolar_id=datos.anio_escolar_id,
        estudiante_id=datos.estudiante_id,
        hito=datos.hito,
        puntaje_global=datos.puntaje_global,
        indicadores=[
            dia.IndicadorEntrada(nombre=item.nombre, puntaje=item.puntaje)
            for item in datos.indicadores
        ],
    )
    auditoria.registrar(
        uow,
        contexto=contexto_de(request, usuario),
        accion="resultado_dia.creado",
        entidad="resultado_dia",
        entidad_id=resultado.id,
        establecimiento_id=establecimiento_id,
        anio_escolar_id=resultado.anio_escolar_id,
        detalle={
            "estudiante_id": resultado.estudiante_id,
            "hito": resultado.hito.value,
            "indicadores": len(datos.indicadores),
        },
    )
    return _detalle(uow, establecimiento_id, resultado.id)


@router.get(
    "/{establecimiento_id}/resultados-dia",
    response_model=list[ResultadoDiaSalida],
    summary="Listar resultados DIA del año",
    description="Filtra por hito, curso y estudiante.",
    dependencies=[Depends(ExigirPermiso("academico.leer"))],
)
def listar_resultados(
    establecimiento_id: str,
    anio_escolar_id: str,
    uow: UowDep,
    hito: HitoDia | None = None,
    curso_id: str | None = None,
    estudiante_id: str | None = None,
) -> list[ResultadoDiaSalida]:
    filas = dia.listar_resultados(
        uow,
        establecimiento_id=establecimiento_id,
        anio_escolar_id=anio_escolar_id,
        hito=hito,
        curso_id=curso_id,
        estudiante_id=estudiante_id,
    )
    indicadores = dia.indicadores_de(uow, [resultado.id for resultado, _, _ in filas])
    return [
        _salida(
            resultado,
            estudiante,
            curso,
            indicadores.get(resultado.id, []),
        )
        for resultado, estudiante, curso in filas
    ]


@router.get(
    "/{establecimiento_id}/resultados-dia/resumen",
    response_model=list[ResumenCursoDiaSalida],
    summary="Resumen DIA por curso y hito",
    description=(
        "Devuelve cada curso del año con la cantidad de estudiantes, cuántos "
        "tienen resultado en el hito y el promedio de sus puntajes globales."
    ),
    dependencies=[Depends(ExigirPermiso("academico.leer"))],
)
def resumen_por_curso(
    establecimiento_id: str,
    anio_escolar_id: str,
    hito: HitoDia,
    uow: UowDep,
) -> list[ResumenCursoDiaSalida]:
    return [
        ResumenCursoDiaSalida(
            curso_id=fila.curso_id,
            curso=fila.curso,
            total_estudiantes=fila.total_estudiantes,
            con_resultado=fila.con_resultado,
            promedio_global=fila.promedio_global,
        )
        for fila in dia.resumen_por_curso(
            uow,
            establecimiento_id=establecimiento_id,
            anio_escolar_id=anio_escolar_id,
            hito=hito,
        )
    ]


@router.get(
    "/{establecimiento_id}/resultados-dia/{resultado_id}",
    response_model=ResultadoDiaSalida,
    summary="Detalle de un resultado DIA",
    dependencies=[Depends(ExigirPermiso("academico.leer"))],
)
def obtener_resultado(
    establecimiento_id: str, resultado_id: str, uow: UowDep
) -> ResultadoDiaSalida:
    return _detalle(uow, establecimiento_id, resultado_id)


@router.patch(
    "/{establecimiento_id}/resultados-dia/{resultado_id}",
    response_model=ResultadoDiaSalida,
    summary="Actualizar puntaje global o indicadores de un resultado DIA",
    description=(
        "Los indicadores, si se envían, reemplazan a los anteriores. El hito y "
        "el estudiante no cambian."
    ),
    dependencies=[Depends(ExigirPermiso("academico.editar"))],
)
def actualizar_resultado(
    establecimiento_id: str,
    resultado_id: str,
    datos: ResultadoDiaActualizar,
    uow: UowDep,
    usuario: UsuarioDep,
    request: Request,
) -> ResultadoDiaSalida:
    cambios = datos.model_dump(exclude_unset=True)
    resultado = dia.actualizar_resultado(
        uow,
        establecimiento_id=establecimiento_id,
        resultado_id=resultado_id,
        cambiar_puntaje_global="puntaje_global" in cambios,
        puntaje_global=cambios.get("puntaje_global"),
        indicadores=(
            [
                dia.IndicadorEntrada(nombre=item.nombre, puntaje=item.puntaje)
                for item in datos.indicadores
            ]
            if datos.indicadores is not None
            else None
        ),
    )
    auditoria.registrar(
        uow,
        contexto=contexto_de(request, usuario),
        accion="resultado_dia.actualizado",
        entidad="resultado_dia",
        entidad_id=resultado.id,
        establecimiento_id=establecimiento_id,
        anio_escolar_id=resultado.anio_escolar_id,
        detalle={"campos": sorted(cambios)},
    )
    return _detalle(uow, establecimiento_id, resultado.id)


@router.delete(
    "/{establecimiento_id}/resultados-dia/{resultado_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Eliminar un resultado DIA",
    dependencies=[Depends(ExigirPermiso("academico.editar"))],
)
def eliminar_resultado(
    establecimiento_id: str,
    resultado_id: str,
    uow: UowDep,
    usuario: UsuarioDep,
    request: Request,
) -> None:
    resultado = dia.eliminar_resultado(
        uow, establecimiento_id=establecimiento_id, resultado_id=resultado_id
    )
    auditoria.registrar(
        uow,
        contexto=contexto_de(request, usuario),
        accion="resultado_dia.eliminado",
        entidad="resultado_dia",
        entidad_id=resultado.id,
        establecimiento_id=establecimiento_id,
        anio_escolar_id=resultado.anio_escolar_id,
        detalle={"hito": resultado.hito.value, "estudiante_id": resultado.estudiante_id},
    )
