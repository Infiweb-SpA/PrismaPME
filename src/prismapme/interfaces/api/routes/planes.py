"""Planes locales, reuniones, acuerdos y asistencia por QR (T2.4)."""

from __future__ import annotations

from datetime import date, datetime

from fastapi import APIRouter, Depends, Request, status
from pydantic import BaseModel, ConfigDict, Field

from prismapme.application import accesos, auditoria, planes
from prismapme.interfaces.api.dependencias import (
    ExigirPermiso,
    UowDep,
    UsuarioDep,
    contexto_de,
)

router = APIRouter(prefix="/establecimientos", tags=["Planes locales"])


class PlanCrear(BaseModel):
    anio_escolar_id: str = Field(min_length=1)
    nombre: str = Field(min_length=2, max_length=120)
    descripcion: str = Field(default="", max_length=2000)


class PlanActualizar(BaseModel):
    nombre: str | None = Field(default=None, min_length=2, max_length=120)
    descripcion: str | None = Field(default=None, max_length=2000)


class PlanSalida(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    anio_escolar_id: str
    nombre: str
    descripcion: str
    creado_en: datetime


class ReunionCrear(BaseModel):
    titulo: str = Field(min_length=2, max_length=200)
    fecha: date
    descripcion: str = Field(default="", max_length=2000)


class ReunionActualizar(BaseModel):
    titulo: str | None = Field(default=None, min_length=2, max_length=200)
    fecha: date | None = None
    descripcion: str | None = Field(default=None, max_length=2000)


class ReunionSalida(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    plan_local_id: str
    anio_escolar_id: str
    titulo: str
    fecha: date
    descripcion: str
    sesion_publica_id: str | None
    creado_en: datetime


class AccesoReunionCrear(BaseModel):
    minutos_vigencia: int = Field(
        default=accesos.MINUTOS_POR_DEFECTO,
        ge=1,
        le=accesos.MINUTOS_MAXIMOS,
    )


class AccesoReunionSalida(BaseModel):
    sesion_publica_id: str
    token: str
    expira_en: datetime


class AcuerdoCrear(BaseModel):
    texto: str = Field(min_length=2, max_length=2000)
    responsable: str | None = Field(default=None, max_length=120)
    fecha_compromiso: date | None = None


class AcuerdoSalida(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    reunion_id: str
    texto: str
    responsable: str | None
    fecha_compromiso: date | None
    creado_en: datetime


@router.get(
    "/{establecimiento_id}/planes-locales",
    response_model=list[PlanSalida],
    summary="Listar planes locales del año",
    dependencies=[Depends(ExigirPermiso("pme.leer"))],
)
def listar_planes(
    establecimiento_id: str, anio_escolar_id: str, uow: UowDep
) -> list[PlanSalida]:
    return [
        PlanSalida.model_validate(plan)
        for plan in planes.listar_planes(
            uow,
            establecimiento_id=establecimiento_id,
            anio_escolar_id=anio_escolar_id,
        )
    ]


@router.post(
    "/{establecimiento_id}/planes-locales",
    response_model=PlanSalida,
    status_code=status.HTTP_201_CREATED,
    summary="Crear plan local",
    dependencies=[Depends(ExigirPermiso("pme.editar"))],
)
def crear_plan(
    establecimiento_id: str,
    datos: PlanCrear,
    uow: UowDep,
    usuario: UsuarioDep,
    request: Request,
) -> PlanSalida:
    plan = planes.crear_plan(
        uow,
        establecimiento_id=establecimiento_id,
        anio_escolar_id=datos.anio_escolar_id,
        nombre=datos.nombre,
        descripcion=datos.descripcion,
    )
    auditoria.registrar(
        uow,
        contexto=contexto_de(request, usuario),
        accion="plan_local.creado",
        entidad="plan_local",
        entidad_id=plan.id,
        establecimiento_id=establecimiento_id,
        anio_escolar_id=plan.anio_escolar_id,
        detalle={"nombre": plan.nombre},
    )
    return PlanSalida.model_validate(plan)


@router.patch(
    "/{establecimiento_id}/planes-locales/{plan_id}",
    response_model=PlanSalida,
    summary="Actualizar plan local",
    dependencies=[Depends(ExigirPermiso("pme.editar"))],
)
def actualizar_plan(
    establecimiento_id: str,
    plan_id: str,
    datos: PlanActualizar,
    uow: UowDep,
    usuario: UsuarioDep,
    request: Request,
) -> PlanSalida:
    cambios = datos.model_dump(exclude_unset=True)
    plan = planes.actualizar_plan(
        uow,
        establecimiento_id=establecimiento_id,
        plan_id=plan_id,
        nombre=cambios.get("nombre"),
        descripcion=cambios.get("descripcion"),
    )
    auditoria.registrar(
        uow,
        contexto=contexto_de(request, usuario),
        accion="plan_local.actualizado",
        entidad="plan_local",
        entidad_id=plan.id,
        establecimiento_id=establecimiento_id,
        anio_escolar_id=plan.anio_escolar_id,
        detalle={"campos": sorted(cambios)},
    )
    return PlanSalida.model_validate(plan)


@router.delete(
    "/{establecimiento_id}/planes-locales/{plan_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Eliminar plan local",
    dependencies=[Depends(ExigirPermiso("pme.editar"))],
)
def eliminar_plan(
    establecimiento_id: str,
    plan_id: str,
    uow: UowDep,
    usuario: UsuarioDep,
    request: Request,
) -> None:
    plan = planes.eliminar_plan(
        uow, establecimiento_id=establecimiento_id, plan_id=plan_id
    )
    auditoria.registrar(
        uow,
        contexto=contexto_de(request, usuario),
        accion="plan_local.eliminado",
        entidad="plan_local",
        entidad_id=plan.id,
        establecimiento_id=establecimiento_id,
        anio_escolar_id=plan.anio_escolar_id,
        detalle={"nombre": plan.nombre},
    )


@router.get(
    "/{establecimiento_id}/planes-locales/{plan_id}/reuniones",
    response_model=list[ReunionSalida],
    summary="Listar reuniones del plan",
    dependencies=[Depends(ExigirPermiso("pme.leer"))],
)
def listar_reuniones(
    establecimiento_id: str, plan_id: str, uow: UowDep
) -> list[ReunionSalida]:
    return [
        ReunionSalida.model_validate(reunion)
        for reunion in planes.listar_reuniones(
            uow, establecimiento_id=establecimiento_id, plan_local_id=plan_id
        )
    ]


@router.post(
    "/{establecimiento_id}/planes-locales/{plan_id}/reuniones",
    response_model=ReunionSalida,
    status_code=status.HTTP_201_CREATED,
    summary="Crear reunión",
    dependencies=[Depends(ExigirPermiso("pme.editar"))],
)
def crear_reunion(
    establecimiento_id: str,
    plan_id: str,
    datos: ReunionCrear,
    uow: UowDep,
    usuario: UsuarioDep,
    request: Request,
) -> ReunionSalida:
    reunion = planes.crear_reunion(
        uow,
        establecimiento_id=establecimiento_id,
        plan_local_id=plan_id,
        titulo=datos.titulo,
        fecha=datos.fecha,
        descripcion=datos.descripcion,
    )
    auditoria.registrar(
        uow,
        contexto=contexto_de(request, usuario),
        accion="reunion.creada",
        entidad="reunion_gestion",
        entidad_id=reunion.id,
        establecimiento_id=establecimiento_id,
        anio_escolar_id=reunion.anio_escolar_id,
        detalle={"titulo": reunion.titulo, "fecha": str(reunion.fecha)},
    )
    return ReunionSalida.model_validate(reunion)


@router.patch(
    "/{establecimiento_id}/reuniones/{reunion_id}",
    response_model=ReunionSalida,
    summary="Actualizar reunión",
    dependencies=[Depends(ExigirPermiso("pme.editar"))],
)
def actualizar_reunion(
    establecimiento_id: str,
    reunion_id: str,
    datos: ReunionActualizar,
    uow: UowDep,
    usuario: UsuarioDep,
    request: Request,
) -> ReunionSalida:
    cambios = datos.model_dump(exclude_unset=True)
    reunion = planes.actualizar_reunion(
        uow,
        establecimiento_id=establecimiento_id,
        reunion_id=reunion_id,
        titulo=cambios.get("titulo"),
        fecha=cambios.get("fecha"),
        descripcion=cambios.get("descripcion"),
    )
    auditoria.registrar(
        uow,
        contexto=contexto_de(request, usuario),
        accion="reunion.actualizada",
        entidad="reunion_gestion",
        entidad_id=reunion.id,
        establecimiento_id=establecimiento_id,
        anio_escolar_id=reunion.anio_escolar_id,
        detalle={"campos": sorted(cambios)},
    )
    return ReunionSalida.model_validate(reunion)


@router.delete(
    "/{establecimiento_id}/reuniones/{reunion_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Eliminar reunión",
    dependencies=[Depends(ExigirPermiso("pme.editar"))],
)
def eliminar_reunion(
    establecimiento_id: str,
    reunion_id: str,
    uow: UowDep,
    usuario: UsuarioDep,
    request: Request,
) -> None:
    reunion = planes.eliminar_reunion(
        uow, establecimiento_id=establecimiento_id, reunion_id=reunion_id
    )
    auditoria.registrar(
        uow,
        contexto=contexto_de(request, usuario),
        accion="reunion.eliminada",
        entidad="reunion_gestion",
        entidad_id=reunion.id,
        establecimiento_id=establecimiento_id,
        anio_escolar_id=reunion.anio_escolar_id,
        detalle={"titulo": reunion.titulo},
    )


@router.post(
    "/{establecimiento_id}/reuniones/{reunion_id}/acceso",
    response_model=AccesoReunionSalida,
    status_code=status.HTTP_201_CREATED,
    summary="Generar enlace QR de asistencia a la reunión",
    description=(
        "Reutiliza el acceso público de F1.6 (tipo REUNION) y la evidencia de "
        "F1.7. El token se devuelve una sola vez."
    ),
    dependencies=[Depends(ExigirPermiso("pme.editar"))],
)
def crear_acceso_reunion(
    establecimiento_id: str,
    reunion_id: str,
    datos: AccesoReunionCrear,
    uow: UowDep,
    usuario: UsuarioDep,
    request: Request,
) -> AccesoReunionSalida:
    creado = planes.crear_acceso_reunion(
        uow,
        establecimiento_id=establecimiento_id,
        reunion_id=reunion_id,
        creada_por_id=usuario.id,
        minutos_vigencia=datos.minutos_vigencia,
    )
    auditoria.registrar(
        uow,
        contexto=contexto_de(request, usuario),
        accion="reunion.acceso.creado",
        entidad="reunion_gestion",
        entidad_id=reunion_id,
        establecimiento_id=establecimiento_id,
        anio_escolar_id=creado.sesion.anio_escolar_id,
        detalle={"sesion_publica_id": creado.sesion.id},
    )
    return AccesoReunionSalida(
        sesion_publica_id=creado.sesion.id,
        token=creado.token,
        expira_en=creado.sesion.expira_en,
    )


@router.get(
    "/{establecimiento_id}/reuniones/{reunion_id}/acuerdos",
    response_model=list[AcuerdoSalida],
    summary="Listar acuerdos de la reunión",
    dependencies=[Depends(ExigirPermiso("pme.leer"))],
)
def listar_acuerdos(
    establecimiento_id: str, reunion_id: str, uow: UowDep
) -> list[AcuerdoSalida]:
    return [
        AcuerdoSalida.model_validate(acuerdo)
        for acuerdo in planes.listar_acuerdos(
            uow, establecimiento_id=establecimiento_id, reunion_id=reunion_id
        )
    ]


@router.post(
    "/{establecimiento_id}/reuniones/{reunion_id}/acuerdos",
    response_model=AcuerdoSalida,
    status_code=status.HTTP_201_CREATED,
    summary="Registrar acuerdo de la reunión",
    dependencies=[Depends(ExigirPermiso("pme.editar"))],
)
def crear_acuerdo(
    establecimiento_id: str,
    reunion_id: str,
    datos: AcuerdoCrear,
    uow: UowDep,
    usuario: UsuarioDep,
    request: Request,
) -> AcuerdoSalida:
    acuerdo = planes.crear_acuerdo(
        uow,
        establecimiento_id=establecimiento_id,
        reunion_id=reunion_id,
        texto=datos.texto,
        responsable=datos.responsable,
        fecha_compromiso=datos.fecha_compromiso,
    )
    auditoria.registrar(
        uow,
        contexto=contexto_de(request, usuario),
        accion="acuerdo.creado",
        entidad="acuerdo_reunion",
        entidad_id=acuerdo.id,
        establecimiento_id=establecimiento_id,
        anio_escolar_id=acuerdo.anio_escolar_id,
        detalle={"reunion_id": reunion_id},
    )
    return AcuerdoSalida.model_validate(acuerdo)


@router.delete(
    "/{establecimiento_id}/reuniones/{reunion_id}/acuerdos/{acuerdo_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Eliminar acuerdo de la reunión",
    dependencies=[Depends(ExigirPermiso("pme.editar"))],
)
def eliminar_acuerdo(
    establecimiento_id: str,
    reunion_id: str,
    acuerdo_id: str,
    uow: UowDep,
    usuario: UsuarioDep,
    request: Request,
) -> None:
    acuerdo = planes.eliminar_acuerdo(
        uow,
        establecimiento_id=establecimiento_id,
        reunion_id=reunion_id,
        acuerdo_id=acuerdo_id,
    )
    auditoria.registrar(
        uow,
        contexto=contexto_de(request, usuario),
        accion="acuerdo.eliminado",
        entidad="acuerdo_reunion",
        entidad_id=acuerdo.id,
        establecimiento_id=establecimiento_id,
        anio_escolar_id=acuerdo.anio_escolar_id,
        detalle={"reunion_id": reunion_id},
    )
