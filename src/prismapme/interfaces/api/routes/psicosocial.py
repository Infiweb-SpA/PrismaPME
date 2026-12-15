"""Derivaciones y seguimiento psicosocial con auditoría de lectura (T5.2)."""

from __future__ import annotations

from datetime import date, datetime

from fastapi import APIRouter, Depends, Request, status
from pydantic import BaseModel, Field

from prismapme.application import auditoria, psicosocial
from prismapme.domain.psicosocial import EstadoDerivacion
from prismapme.infrastructure.db.models import (
    Curso,
    DerivacionPsicosocial,
    Estudiante,
)
from prismapme.interfaces.api.dependencias import (
    ExigirPermiso,
    UowDep,
    UsuarioDep,
    contexto_de,
)

router = APIRouter(prefix="/establecimientos", tags=["Psicosocial"])


class DerivacionCrear(BaseModel):
    anio_escolar_id: str = Field(min_length=1)
    estudiante_id: str = Field(min_length=1)
    motivo: str = Field(min_length=1, max_length=1000)


class EstadoDerivacionEntrada(BaseModel):
    estado: EstadoDerivacion


class FichaEntrada(BaseModel):
    antecedentes: str = Field(default="", max_length=8000)
    observaciones: str = Field(default="", max_length=8000)
    plan_intervencion: str = Field(default="", max_length=8000)


class SeguimientoEntrada(BaseModel):
    fecha: date | None = None
    descripcion: str = Field(min_length=1, max_length=4000)


class DerivacionResumenSalida(BaseModel):
    id: str
    anio_escolar_id: str
    estudiante_id: str
    run: str
    nombres: str
    apellidos: str
    curso_id: str
    curso: str
    estado: EstadoDerivacion
    creado_en: datetime
    actualizado_en: datetime


class FichaSalida(BaseModel):
    id: str
    antecedentes: str
    observaciones: str
    plan_intervencion: str
    creado_en: datetime
    actualizado_en: datetime


class SeguimientoSalida(BaseModel):
    id: str
    fecha: date
    descripcion: str
    creado_en: datetime


class DerivacionDetalleSalida(DerivacionResumenSalida):
    motivo: str
    ficha: FichaSalida | None
    seguimientos: list[SeguimientoSalida]


def _resumen(
    derivacion: DerivacionPsicosocial,
    estudiante: Estudiante,
    curso: Curso,
) -> DerivacionResumenSalida:
    return DerivacionResumenSalida(
        id=derivacion.id,
        anio_escolar_id=derivacion.anio_escolar_id,
        estudiante_id=estudiante.id,
        run=estudiante.run,
        nombres=estudiante.nombres,
        apellidos=estudiante.apellidos,
        curso_id=curso.id,
        curso=curso.nombre,
        estado=derivacion.estado,
        creado_en=derivacion.creado_en,
        actualizado_en=derivacion.actualizado_en,
    )


def _resumen_de(
    uow: UowDep, establecimiento_id: str, derivacion_id: str
) -> DerivacionResumenSalida:
    detalle = psicosocial.detalle_derivacion(
        uow, establecimiento_id=establecimiento_id, derivacion_id=derivacion_id
    )
    return _resumen(detalle.derivacion, detalle.estudiante, detalle.curso)


@router.post(
    "/{establecimiento_id}/derivaciones-psicosociales",
    response_model=DerivacionResumenSalida,
    status_code=status.HTTP_201_CREATED,
    summary="Crear derivación psicosocial",
    description=(
        "El motivo se cifra en reposo y solo se devuelve en el detalle de la "
        "ficha. La respuesta de alta no incluye campos clínicos."
    ),
    dependencies=[Depends(ExigirPermiso("psicosocial.editar"))],
)
def crear_derivacion(
    establecimiento_id: str,
    datos: DerivacionCrear,
    uow: UowDep,
    usuario: UsuarioDep,
    request: Request,
) -> DerivacionResumenSalida:
    derivacion = psicosocial.crear_derivacion(
        uow,
        establecimiento_id=establecimiento_id,
        anio_escolar_id=datos.anio_escolar_id,
        estudiante_id=datos.estudiante_id,
        motivo=datos.motivo,
        creada_por_id=usuario.id,
    )
    auditoria.registrar(
        uow,
        contexto=contexto_de(request, usuario),
        accion="psicosocial.derivacion.creada",
        entidad="derivacion_psicosocial",
        entidad_id=derivacion.id,
        establecimiento_id=establecimiento_id,
        anio_escolar_id=derivacion.anio_escolar_id,
        detalle={"estudiante_id": derivacion.estudiante_id},
    )
    return _resumen_de(uow, establecimiento_id, derivacion.id)


@router.get(
    "/{establecimiento_id}/derivaciones-psicosociales",
    response_model=list[DerivacionResumenSalida],
    summary="Listar derivaciones psicosociales (sin campos clínicos)",
    description=(
        "Devuelve solo metadatos de la derivación: estudiante, curso, estado y "
        "fechas. No incluye motivo, ficha ni seguimientos. La lectura queda auditada."
    ),
    dependencies=[Depends(ExigirPermiso("psicosocial.leer"))],
)
def listar_derivaciones(
    establecimiento_id: str,
    anio_escolar_id: str,
    uow: UowDep,
    usuario: UsuarioDep,
    request: Request,
    estado: EstadoDerivacion | None = None,
    estudiante_id: str | None = None,
) -> list[DerivacionResumenSalida]:
    filas = psicosocial.listar_derivaciones(
        uow,
        establecimiento_id=establecimiento_id,
        anio_escolar_id=anio_escolar_id,
        estado=estado,
        estudiante_id=estudiante_id,
    )
    auditoria.registrar(
        uow,
        contexto=contexto_de(request, usuario),
        accion="psicosocial.derivaciones.listadas",
        entidad="derivacion_psicosocial",
        establecimiento_id=establecimiento_id,
        anio_escolar_id=anio_escolar_id,
        detalle={"cantidad": len(filas), "estado": estado.value if estado else None},
    )
    return [_resumen(derivacion, estudiante, curso) for derivacion, estudiante, curso in filas]


@router.get(
    "/{establecimiento_id}/derivaciones-psicosociales/{derivacion_id}",
    response_model=DerivacionDetalleSalida,
    summary="Detalle clínico de una derivación (lectura auditada)",
    description=(
        "Devuelve motivo, ficha y seguimientos descifrados. Cada lectura "
        "registra auditoría psicosocial.ficha.leida sin copiar el contenido clínico."
    ),
    dependencies=[Depends(ExigirPermiso("psicosocial.leer"))],
)
def obtener_derivacion(
    establecimiento_id: str,
    derivacion_id: str,
    uow: UowDep,
    usuario: UsuarioDep,
    request: Request,
) -> DerivacionDetalleSalida:
    detalle = psicosocial.detalle_derivacion(
        uow, establecimiento_id=establecimiento_id, derivacion_id=derivacion_id
    )
    auditoria.registrar(
        uow,
        contexto=contexto_de(request, usuario),
        accion="psicosocial.ficha.leida",
        entidad="derivacion_psicosocial",
        entidad_id=detalle.derivacion.id,
        establecimiento_id=establecimiento_id,
        anio_escolar_id=detalle.derivacion.anio_escolar_id,
        detalle={"estudiante_id": detalle.derivacion.estudiante_id},
    )
    resumen = _resumen(detalle.derivacion, detalle.estudiante, detalle.curso)
    return DerivacionDetalleSalida(
        **resumen.model_dump(),
        motivo=detalle.motivo,
        ficha=(
            FichaSalida(
                id=detalle.ficha.id,
                antecedentes=detalle.ficha.antecedentes,
                observaciones=detalle.ficha.observaciones,
                plan_intervencion=detalle.ficha.plan_intervencion,
                creado_en=detalle.ficha.creado_en,
                actualizado_en=detalle.ficha.actualizado_en,
            )
            if detalle.ficha is not None
            else None
        ),
        seguimientos=[
            SeguimientoSalida(
                id=item.id,
                fecha=item.fecha,
                descripcion=item.descripcion,
                creado_en=item.creado_en,
            )
            for item in detalle.seguimientos
        ],
    )


@router.patch(
    "/{establecimiento_id}/derivaciones-psicosociales/{derivacion_id}",
    response_model=DerivacionResumenSalida,
    summary="Cambiar estado de una derivación psicosocial",
    description="Transiciones: PENDIENTE → EN_SEGUIMIENTO/CERRADA; EN_SEGUIMIENTO → CERRADA.",
    dependencies=[Depends(ExigirPermiso("psicosocial.editar"))],
)
def actualizar_estado_derivacion(
    establecimiento_id: str,
    derivacion_id: str,
    datos: EstadoDerivacionEntrada,
    uow: UowDep,
    usuario: UsuarioDep,
    request: Request,
) -> DerivacionResumenSalida:
    derivacion = psicosocial.actualizar_estado_derivacion(
        uow,
        establecimiento_id=establecimiento_id,
        derivacion_id=derivacion_id,
        estado=datos.estado,
    )
    auditoria.registrar(
        uow,
        contexto=contexto_de(request, usuario),
        accion="psicosocial.derivacion.actualizada",
        entidad="derivacion_psicosocial",
        entidad_id=derivacion.id,
        establecimiento_id=establecimiento_id,
        anio_escolar_id=derivacion.anio_escolar_id,
        detalle={"estado": derivacion.estado.value},
    )
    return _resumen_de(uow, establecimiento_id, derivacion.id)


@router.put(
    "/{establecimiento_id}/derivaciones-psicosociales/{derivacion_id}/ficha",
    response_model=FichaSalida,
    summary="Guardar o actualizar la ficha clínica de una derivación",
    description="Los textos se normalizan y cifran en reposo.",
    dependencies=[Depends(ExigirPermiso("psicosocial.editar"))],
)
def guardar_ficha(
    establecimiento_id: str,
    derivacion_id: str,
    datos: FichaEntrada,
    uow: UowDep,
    usuario: UsuarioDep,
    request: Request,
) -> FichaSalida:
    ficha = psicosocial.guardar_ficha(
        uow,
        establecimiento_id=establecimiento_id,
        derivacion_id=derivacion_id,
        antecedentes=datos.antecedentes,
        observaciones=datos.observaciones,
        plan_intervencion=datos.plan_intervencion,
    )
    derivacion = psicosocial.detalle_derivacion(
        uow, establecimiento_id=establecimiento_id, derivacion_id=derivacion_id
    ).derivacion
    auditoria.registrar(
        uow,
        contexto=contexto_de(request, usuario),
        accion="psicosocial.ficha.actualizada",
        entidad="ficha_psicosocial",
        entidad_id=ficha.id,
        establecimiento_id=establecimiento_id,
        anio_escolar_id=derivacion.anio_escolar_id,
        detalle={"derivacion_id": derivacion_id},
    )
    return FichaSalida(
        id=ficha.id,
        antecedentes=ficha.antecedentes,
        observaciones=ficha.observaciones,
        plan_intervencion=ficha.plan_intervencion,
        creado_en=ficha.creado_en,
        actualizado_en=ficha.actualizado_en,
    )


@router.post(
    "/{establecimiento_id}/derivaciones-psicosociales/{derivacion_id}/seguimientos",
    response_model=SeguimientoSalida,
    status_code=status.HTTP_201_CREATED,
    summary="Agregar un seguimiento a la derivación psicosocial",
    dependencies=[Depends(ExigirPermiso("psicosocial.editar"))],
)
def crear_seguimiento(
    establecimiento_id: str,
    derivacion_id: str,
    datos: SeguimientoEntrada,
    uow: UowDep,
    usuario: UsuarioDep,
    request: Request,
) -> SeguimientoSalida:
    seguimiento = psicosocial.crear_seguimiento(
        uow,
        establecimiento_id=establecimiento_id,
        derivacion_id=derivacion_id,
        descripcion=datos.descripcion,
        fecha=datos.fecha,
        creada_por_id=usuario.id,
    )
    derivacion = psicosocial.detalle_derivacion(
        uow, establecimiento_id=establecimiento_id, derivacion_id=derivacion_id
    ).derivacion
    auditoria.registrar(
        uow,
        contexto=contexto_de(request, usuario),
        accion="psicosocial.seguimiento.creado",
        entidad="seguimiento_psicosocial",
        entidad_id=seguimiento.id,
        establecimiento_id=establecimiento_id,
        anio_escolar_id=derivacion.anio_escolar_id,
        detalle={"derivacion_id": derivacion_id},
    )
    return SeguimientoSalida(
        id=seguimiento.id,
        fecha=seguimiento.fecha,
        descripcion=seguimiento.descripcion,
        creado_en=seguimiento.creado_en,
    )
