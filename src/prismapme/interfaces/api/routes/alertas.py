"""Configuración de reglas de alerta (T5.0)."""

from __future__ import annotations

from datetime import datetime

from fastapi import APIRouter, Depends, Request, status
from pydantic import BaseModel, ConfigDict, Field

from prismapme.application import alertas, auditoria, motor_alertas
from prismapme.domain.alertas import (
    DestinatarioAlerta,
    EstadoAlerta,
    OperadorAlerta,
    TipoAlerta,
)
from prismapme.infrastructure.db.models import Alerta, Curso, Estudiante, ReglaAlerta
from prismapme.interfaces.api.dependencias import (
    ExigirPermiso,
    UowDep,
    UsuarioDep,
    contexto_de,
)

router = APIRouter(prefix="/establecimientos", tags=["Alertas"])


class ReglaAlertaCrear(BaseModel):
    anio_escolar_id: str = Field(min_length=1)
    nombre: str = Field(min_length=2, max_length=160)
    descripcion: str = Field(default="", max_length=1000)
    tipo: TipoAlerta
    operador: OperadorAlerta = OperadorAlerta.MENOR_O_IGUAL
    umbral: float = Field(ge=0, le=100)
    destinatario: DestinatarioAlerta
    activa: bool = True


class ReglaAlertaActualizar(BaseModel):
    nombre: str | None = Field(default=None, min_length=2, max_length=160)
    descripcion: str | None = Field(default=None, max_length=1000)
    tipo: TipoAlerta | None = None
    operador: OperadorAlerta | None = None
    umbral: float | None = Field(default=None, ge=0, le=100)
    destinatario: DestinatarioAlerta | None = None
    activa: bool | None = None


class ReglaAlertaSalida(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    anio_escolar_id: str
    nombre: str
    descripcion: str
    tipo: TipoAlerta
    operador: OperadorAlerta
    umbral: float
    destinatario: DestinatarioAlerta
    activa: bool
    creado_en: datetime
    actualizado_en: datetime


class GenerarAlertasEntrada(BaseModel):
    anio_escolar_id: str = Field(min_length=1)


class GeneracionAlertasSalida(BaseModel):
    reglas_evaluadas: int
    alertas_creadas: int
    alertas_omitidas: int


class EstadoAlertaEntrada(BaseModel):
    estado: EstadoAlerta


class AlertaSalida(BaseModel):
    id: str
    anio_escolar_id: str
    regla_id: str
    regla_nombre: str
    tipo: TipoAlerta
    estudiante_id: str
    run: str
    nombres: str
    apellidos: str
    curso_id: str
    curso: str
    periodo: str
    valor: float
    umbral: float
    operador: OperadorAlerta
    destinatario: DestinatarioAlerta
    estado: EstadoAlerta
    mensaje: str
    sugerencia: str | None
    creado_en: datetime
    actualizado_en: datetime


def _salida_alerta(
    alerta: Alerta,
    estudiante: Estudiante,
    curso: Curso,
    regla: ReglaAlerta,
) -> AlertaSalida:
    return AlertaSalida(
        id=alerta.id,
        anio_escolar_id=alerta.anio_escolar_id,
        regla_id=alerta.regla_id,
        regla_nombre=regla.nombre,
        tipo=alerta.tipo,
        estudiante_id=estudiante.id,
        run=estudiante.run,
        nombres=estudiante.nombres,
        apellidos=estudiante.apellidos,
        curso_id=curso.id,
        curso=curso.nombre,
        periodo=alerta.periodo,
        valor=alerta.valor,
        umbral=alerta.umbral,
        operador=alerta.operador,
        destinatario=alerta.destinatario,
        estado=alerta.estado,
        mensaje=alerta.mensaje,
        sugerencia=alerta.sugerencia,
        creado_en=alerta.creado_en,
        actualizado_en=alerta.actualizado_en,
    )


@router.post(
    "/{establecimiento_id}/alertas/generar",
    response_model=GeneracionAlertasSalida,
    summary="Generar alertas evaluando las reglas activas del año",
    description=(
        "Evalúa las reglas activas sobre Appoderado (promedio de notas por "
        "período), hitos DIA (puntaje global) y logro en talleres. No duplica "
        "alertas de la misma regla, estudiante y período."
    ),
    dependencies=[Depends(ExigirPermiso("alertas.editar"))],
)
def generar_alertas(
    establecimiento_id: str,
    datos: GenerarAlertasEntrada,
    uow: UowDep,
    usuario: UsuarioDep,
    request: Request,
) -> GeneracionAlertasSalida:
    resultado = motor_alertas.generar_alertas(
        uow,
        establecimiento_id=establecimiento_id,
        anio_escolar_id=datos.anio_escolar_id,
    )
    auditoria.registrar(
        uow,
        contexto=contexto_de(request, usuario),
        accion="alertas.generadas",
        entidad="alerta",
        establecimiento_id=establecimiento_id,
        anio_escolar_id=datos.anio_escolar_id,
        detalle={
            "reglas_evaluadas": resultado.reglas_evaluadas,
            "alertas_creadas": resultado.alertas_creadas,
            "alertas_omitidas": resultado.alertas_omitidas,
        },
    )
    return GeneracionAlertasSalida(
        reglas_evaluadas=resultado.reglas_evaluadas,
        alertas_creadas=resultado.alertas_creadas,
        alertas_omitidas=resultado.alertas_omitidas,
    )


@router.get(
    "/{establecimiento_id}/alertas",
    response_model=list[AlertaSalida],
    summary="Listar alertas generadas del año",
    description="Filtra por tipo, destinatario, estado y curso.",
    dependencies=[Depends(ExigirPermiso("alertas.leer"))],
)
def listar_alertas(
    establecimiento_id: str,
    anio_escolar_id: str,
    uow: UowDep,
    tipo: TipoAlerta | None = None,
    destinatario: DestinatarioAlerta | None = None,
    estado: EstadoAlerta | None = None,
    curso_id: str | None = None,
) -> list[AlertaSalida]:
    return [
        _salida_alerta(alerta, estudiante, curso, regla)
        for alerta, estudiante, curso, regla in motor_alertas.listar_alertas(
            uow,
            establecimiento_id=establecimiento_id,
            anio_escolar_id=anio_escolar_id,
            tipo=tipo,
            destinatario=destinatario,
            estado=estado,
            curso_id=curso_id,
        )
    ]


@router.patch(
    "/{establecimiento_id}/alertas/{alerta_id}",
    response_model=AlertaSalida,
    summary="Actualizar el estado de una alerta",
    dependencies=[Depends(ExigirPermiso("alertas.editar"))],
)
def actualizar_estado_alerta(
    establecimiento_id: str,
    alerta_id: str,
    datos: EstadoAlertaEntrada,
    uow: UowDep,
    usuario: UsuarioDep,
    request: Request,
) -> AlertaSalida:
    alerta = motor_alertas.actualizar_estado_alerta(
        uow,
        establecimiento_id=establecimiento_id,
        alerta_id=alerta_id,
        estado=datos.estado,
    )
    auditoria.registrar(
        uow,
        contexto=contexto_de(request, usuario),
        accion="alerta.estado_actualizado",
        entidad="alerta",
        entidad_id=alerta.id,
        establecimiento_id=establecimiento_id,
        anio_escolar_id=alerta.anio_escolar_id,
        detalle={"estado": datos.estado.value},
    )
    alerta_vista, estudiante, curso, regla = motor_alertas.detalle_alerta(
        uow, establecimiento_id=establecimiento_id, alerta_id=alerta.id
    )
    return _salida_alerta(alerta_vista, estudiante, curso, regla)


@router.get(
    "/{establecimiento_id}/reglas-alerta",
    response_model=list[ReglaAlertaSalida],
    summary="Listar reglas de alerta",
    description="Filtra por año escolar, tipo, destinatario y activación.",
    dependencies=[Depends(ExigirPermiso("alertas.leer"))],
)
def listar_reglas(
    establecimiento_id: str,
    uow: UowDep,
    anio_escolar_id: str | None = None,
    tipo: TipoAlerta | None = None,
    destinatario: DestinatarioAlerta | None = None,
    activa: bool | None = None,
) -> list[ReglaAlertaSalida]:
    return [
        ReglaAlertaSalida.model_validate(regla)
        for regla in alertas.listar_reglas(
            uow,
            establecimiento_id=establecimiento_id,
            anio_escolar_id=anio_escolar_id,
            tipo=tipo,
            destinatario=destinatario,
            activa=activa,
        )
    ]


@router.post(
    "/{establecimiento_id}/reglas-alerta",
    response_model=ReglaAlertaSalida,
    status_code=status.HTTP_201_CREATED,
    summary="Crear regla de alerta",
    description=(
        "El nombre es único dentro del año escolar. El umbral va en escala 0..100 "
        "y el destinatario es un rol del establecimiento."
    ),
    dependencies=[Depends(ExigirPermiso("alertas.editar"))],
)
def crear_regla(
    establecimiento_id: str,
    datos: ReglaAlertaCrear,
    uow: UowDep,
    usuario: UsuarioDep,
    request: Request,
) -> ReglaAlertaSalida:
    regla = alertas.crear_regla(
        uow,
        establecimiento_id=establecimiento_id,
        anio_escolar_id=datos.anio_escolar_id,
        nombre=datos.nombre,
        descripcion=datos.descripcion,
        tipo=datos.tipo,
        operador=datos.operador,
        umbral=datos.umbral,
        destinatario=datos.destinatario,
        activa=datos.activa,
    )
    auditoria.registrar(
        uow,
        contexto=contexto_de(request, usuario),
        accion="regla_alerta.creada",
        entidad="regla_alerta",
        entidad_id=regla.id,
        establecimiento_id=establecimiento_id,
        anio_escolar_id=regla.anio_escolar_id,
        detalle={
            "nombre": regla.nombre,
            "tipo": regla.tipo.value,
            "destinatario": regla.destinatario.value,
            "umbral": regla.umbral,
            "activa": regla.activa,
        },
    )
    return ReglaAlertaSalida.model_validate(regla)


@router.get(
    "/{establecimiento_id}/reglas-alerta/{regla_id}",
    response_model=ReglaAlertaSalida,
    summary="Detalle de una regla de alerta",
    dependencies=[Depends(ExigirPermiso("alertas.leer"))],
)
def obtener_regla(
    establecimiento_id: str, regla_id: str, uow: UowDep
) -> ReglaAlertaSalida:
    return ReglaAlertaSalida.model_validate(
        alertas.obtener_regla(
            uow, establecimiento_id=establecimiento_id, regla_id=regla_id
        )
    )


@router.patch(
    "/{establecimiento_id}/reglas-alerta/{regla_id}",
    response_model=ReglaAlertaSalida,
    summary="Actualizar regla de alerta",
    dependencies=[Depends(ExigirPermiso("alertas.editar"))],
)
def actualizar_regla(
    establecimiento_id: str,
    regla_id: str,
    datos: ReglaAlertaActualizar,
    uow: UowDep,
    usuario: UsuarioDep,
    request: Request,
) -> ReglaAlertaSalida:
    cambios = datos.model_dump(exclude_unset=True)
    regla = alertas.actualizar_regla(
        uow,
        establecimiento_id=establecimiento_id,
        regla_id=regla_id,
        nombre=cambios.get("nombre"),
        descripcion=cambios.get("descripcion"),
        tipo=cambios.get("tipo"),
        operador=cambios.get("operador"),
        umbral=cambios.get("umbral"),
        destinatario=cambios.get("destinatario"),
        activa=cambios.get("activa"),
    )
    auditoria.registrar(
        uow,
        contexto=contexto_de(request, usuario),
        accion="regla_alerta.actualizada",
        entidad="regla_alerta",
        entidad_id=regla.id,
        establecimiento_id=establecimiento_id,
        anio_escolar_id=regla.anio_escolar_id,
        detalle={"campos": sorted(cambios)},
    )
    return ReglaAlertaSalida.model_validate(regla)


@router.delete(
    "/{establecimiento_id}/reglas-alerta/{regla_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Eliminar regla de alerta",
    dependencies=[Depends(ExigirPermiso("alertas.editar"))],
)
def eliminar_regla(
    establecimiento_id: str,
    regla_id: str,
    uow: UowDep,
    usuario: UsuarioDep,
    request: Request,
) -> None:
    regla = alertas.eliminar_regla(
        uow, establecimiento_id=establecimiento_id, regla_id=regla_id
    )
    auditoria.registrar(
        uow,
        contexto=contexto_de(request, usuario),
        accion="regla_alerta.eliminada",
        entidad="regla_alerta",
        entidad_id=regla.id,
        establecimiento_id=establecimiento_id,
        anio_escolar_id=regla.anio_escolar_id,
        detalle={"nombre": regla.nombre, "tipo": regla.tipo.value},
    )
