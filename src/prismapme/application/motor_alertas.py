"""Motor de reglas y alertas automáticas (T5.1)."""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from typing import Any

from sqlalchemy import select

from prismapme.domain.alertas import (
    DestinatarioAlerta,
    EstadoAlerta,
    TipoAlerta,
    construir_mensaje_alerta,
    evaluar_umbral,
    sugerencia_para_tipo,
)
from prismapme.domain.nucleo.reglas import exigir_editable
from prismapme.errores import NoEncontrado
from prismapme.infrastructure.db.models import (
    Alerta,
    AnioEscolar,
    Curso,
    Estudiante,
    EvaluacionEstudiante,
    RegistroAcademico,
    ReglaAlerta,
    ResultadoDia,
)
from prismapme.infrastructure.db.repository import RepositorioBase
from prismapme.infrastructure.db.unit_of_work import Alcance, UnitOfWork

PERIODO_HABILIDADES = "Anual"
Candidato = tuple[str, str, float]


@dataclass(frozen=True)
class ResultadoGeneracion:
    reglas_evaluadas: int
    alertas_creadas: int
    alertas_omitidas: int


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


def _promedio(valores: list[float]) -> float:
    return round(sum(valores) / len(valores), 2)


def _candidatos_academicos(
    uow: UnitOfWork, establecimiento_id: str, anio_escolar_id: str
) -> list[Candidato]:
    registros = list(
        uow.requiere_sesion()
        .scalars(
            select(RegistroAcademico).where(
                RegistroAcademico.establecimiento_id == establecimiento_id,
                RegistroAcademico.anio_escolar_id == anio_escolar_id,
            )
        )
        .all()
    )
    agrupados: dict[tuple[str, str], list[float]] = defaultdict(list)
    for registro in registros:
        if registro.nota is None:
            continue
        periodo = (registro.periodo or "General").strip() or "General"
        agrupados[(registro.estudiante_id, periodo)].append(float(registro.nota))
    return sorted(
        (
            (estudiante_id, periodo, _promedio(notas))
            for (estudiante_id, periodo), notas in agrupados.items()
        ),
        key=lambda item: (item[0], item[1]),
    )


def _candidatos_dia(
    uow: UnitOfWork, establecimiento_id: str, anio_escolar_id: str
) -> list[Candidato]:
    resultados = list(
        uow.requiere_sesion()
        .scalars(
            select(ResultadoDia).where(
                ResultadoDia.establecimiento_id == establecimiento_id,
                ResultadoDia.anio_escolar_id == anio_escolar_id,
            )
        )
        .all()
    )
    candidatos: list[Candidato] = []
    for resultado in resultados:
        if resultado.puntaje_global is None:
            continue
        candidatos.append(
            (
                resultado.estudiante_id,
                resultado.hito.value,
                round(float(resultado.puntaje_global), 2),
            )
        )
    return sorted(candidatos, key=lambda item: (item[0], item[1]))


def _candidatos_habilidad(
    uow: UnitOfWork, establecimiento_id: str, anio_escolar_id: str
) -> list[Candidato]:
    evaluaciones = list(
        uow.requiere_sesion()
        .scalars(
            select(EvaluacionEstudiante).where(
                EvaluacionEstudiante.establecimiento_id == establecimiento_id,
                EvaluacionEstudiante.anio_escolar_id == anio_escolar_id,
            )
        )
        .all()
    )
    por_estudiante: dict[str, list[float]] = defaultdict(list)
    for evaluacion in evaluaciones:
        por_estudiante[evaluacion.estudiante_id].append(
            float(evaluacion.porcentaje_logro)
        )
    return sorted(
        (
            (estudiante_id, PERIODO_HABILIDADES, _promedio(logros))
            for estudiante_id, logros in por_estudiante.items()
        ),
        key=lambda item: (item[0], item[1]),
    )


def _candidatos(
    uow: UnitOfWork, tipo: TipoAlerta, establecimiento_id: str, anio_escolar_id: str
) -> list[Candidato]:
    if tipo is TipoAlerta.BRECHA_ACADEMICA:
        return _candidatos_academicos(uow, establecimiento_id, anio_escolar_id)
    if tipo is TipoAlerta.BRECHA_DIA:
        return _candidatos_dia(uow, establecimiento_id, anio_escolar_id)
    if tipo is TipoAlerta.HABILIDAD:
        return _candidatos_habilidad(uow, establecimiento_id, anio_escolar_id)
    # CONVIVENCIA aún no tiene fuente de datos (T5.3).
    return []


def generar_alertas(
    uow: UnitOfWork, *, establecimiento_id: str, anio_escolar_id: str
) -> ResultadoGeneracion:
    anio = _anio_editable(uow, establecimiento_id, anio_escolar_id)
    sesion = uow.requiere_sesion()

    reglas = list(
        sesion.scalars(
            select(ReglaAlerta)
            .where(
                ReglaAlerta.establecimiento_id == establecimiento_id,
                ReglaAlerta.anio_escolar_id == anio.id,
                ReglaAlerta.activa.is_(True),
            )
            .order_by(ReglaAlerta.nombre)
        )
    )
    existentes = {
        (regla_id, estudiante_id, periodo)
        for regla_id, estudiante_id, periodo in sesion.execute(
            select(Alerta.regla_id, Alerta.estudiante_id, Alerta.periodo).where(
                Alerta.establecimiento_id == establecimiento_id,
                Alerta.anio_escolar_id == anio.id,
            )
        ).all()
    }

    cache: dict[TipoAlerta, list[Candidato]] = {}
    creadas = 0
    omitidas = 0
    for regla in reglas:
        if regla.tipo not in cache:
            cache[regla.tipo] = _candidatos(
                uow, regla.tipo, establecimiento_id, anio.id
            )
        for estudiante_id, periodo, valor in cache[regla.tipo]:
            if not evaluar_umbral(valor, regla.umbral, regla.operador):
                continue
            clave = (regla.id, estudiante_id, periodo)
            if clave in existentes:
                omitidas += 1
                continue
            sesion.add(
                Alerta(
                    establecimiento_id=establecimiento_id,
                    anio_escolar_id=anio.id,
                    regla_id=regla.id,
                    estudiante_id=estudiante_id,
                    tipo=regla.tipo,
                    periodo=periodo,
                    valor=valor,
                    umbral=regla.umbral,
                    operador=regla.operador,
                    destinatario=regla.destinatario,
                    estado=EstadoAlerta.ABIERTA,
                    mensaje=construir_mensaje_alerta(
                        tipo=regla.tipo,
                        valor=valor,
                        periodo=periodo,
                        operador=regla.operador,
                        umbral=regla.umbral,
                    ),
                    sugerencia=sugerencia_para_tipo(regla.tipo),
                )
            )
            existentes.add(clave)
            creadas += 1

    sesion.flush()
    return ResultadoGeneracion(
        reglas_evaluadas=len(reglas),
        alertas_creadas=creadas,
        alertas_omitidas=omitidas,
    )


def _consulta_alertas(establecimiento_id: str) -> Any:
    return (
        select(Alerta, Estudiante, Curso, ReglaAlerta)
        .join(Estudiante, Alerta.estudiante_id == Estudiante.id)
        .join(Curso, Estudiante.curso_id == Curso.id)
        .join(ReglaAlerta, Alerta.regla_id == ReglaAlerta.id)
        .where(
            Alerta.establecimiento_id == establecimiento_id,
            Estudiante.establecimiento_id == establecimiento_id,
            Curso.establecimiento_id == establecimiento_id,
            ReglaAlerta.establecimiento_id == establecimiento_id,
        )
    )


def listar_alertas(
    uow: UnitOfWork,
    *,
    establecimiento_id: str,
    anio_escolar_id: str,
    tipo: TipoAlerta | None = None,
    destinatario: DestinatarioAlerta | None = None,
    estado: EstadoAlerta | None = None,
    curso_id: str | None = None,
) -> list[tuple[Alerta, Estudiante, Curso, ReglaAlerta]]:
    anio = _anio(uow, establecimiento_id, anio_escolar_id)
    sentencia = _consulta_alertas(establecimiento_id).where(
        Alerta.anio_escolar_id == anio.id
    )
    if tipo is not None:
        sentencia = sentencia.where(Alerta.tipo == tipo)
    if destinatario is not None:
        sentencia = sentencia.where(Alerta.destinatario == destinatario)
    if estado is not None:
        sentencia = sentencia.where(Alerta.estado == estado)
    if curso_id is not None:
        sentencia = sentencia.where(Estudiante.curso_id == curso_id)
    filas = uow.requiere_sesion().execute(
        sentencia.order_by(Estudiante.apellidos, Estudiante.nombres, Alerta.periodo)
    ).all()
    return [(fila[0], fila[1], fila[2], fila[3]) for fila in filas]


def detalle_alerta(
    uow: UnitOfWork, *, establecimiento_id: str, alerta_id: str
) -> tuple[Alerta, Estudiante, Curso, ReglaAlerta]:
    fila = uow.requiere_sesion().execute(
        _consulta_alertas(establecimiento_id).where(Alerta.id == alerta_id)
    ).first()
    if fila is None:
        raise NoEncontrado("La alerta no existe en este establecimiento.")
    return fila[0], fila[1], fila[2], fila[3]


def actualizar_estado_alerta(
    uow: UnitOfWork,
    *,
    establecimiento_id: str,
    alerta_id: str,
    estado: EstadoAlerta,
) -> Alerta:
    alerta = RepositorioBase(
        Alerta, uow.requiere_sesion(), Alcance(establecimiento_id)
    ).obtener(alerta_id)
    if alerta is None:
        raise NoEncontrado("La alerta no existe en este establecimiento.")
    _anio_editable(uow, establecimiento_id, alerta.anio_escolar_id)
    alerta.estado = estado
    uow.requiere_sesion().flush()
    return alerta
