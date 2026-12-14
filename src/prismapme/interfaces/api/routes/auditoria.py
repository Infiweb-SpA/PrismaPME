"""Consulta del registro de auditoría (F1.4).

Se consulta siempre dentro de un establecimiento: pedir el historial "global"
mezclaría datos entre colegios.
"""

from __future__ import annotations

import json
from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel

from prismapme.application import auditoria
from prismapme.interfaces.api.dependencias import ExigirPermiso, UowDep

router = APIRouter(prefix="/auditoria", tags=["auditoría"])


class RegistroSalida(BaseModel):
    id: str
    creado_en: datetime
    usuario_id: str | None
    accion: str
    entidad: str
    entidad_id: str | None
    anio_escolar_id: str | None
    detalle: dict[str, object] | None
    ip: str | None
    request_id: str | None


def _salida(registro: object) -> RegistroSalida:
    from prismapme.infrastructure.db.models import AuditLog

    assert isinstance(registro, AuditLog)
    detalle: dict[str, object] | None = None
    if registro.detalle:
        try:
            detalle = json.loads(registro.detalle)
        except json.JSONDecodeError:
            detalle = {"texto": registro.detalle}

    return RegistroSalida(
        id=registro.id,
        creado_en=registro.creado_en,
        usuario_id=registro.usuario_id,
        accion=registro.accion,
        entidad=registro.entidad,
        entidad_id=registro.entidad_id,
        anio_escolar_id=registro.anio_escolar_id,
        detalle=detalle,
        ip=registro.ip,
        request_id=registro.request_id,
    )


@router.get(
    "",
    response_model=list[RegistroSalida],
    summary="Consultar auditoría de un establecimiento",
    dependencies=[Depends(ExigirPermiso("auditoria.leer"))],
)
def listar_auditoria(
    uow: UowDep,
    establecimiento_id: Annotated[str, Query(description="Establecimiento a consultar.")],
    entidad: Annotated[str | None, Query(description="Filtrar por entidad.")] = None,
    accion: Annotated[str | None, Query(description="Filtrar por acción.")] = None,
    usuario_id: Annotated[str | None, Query(description="Filtrar por usuario.")] = None,
    desde: Annotated[datetime | None, Query()] = None,
    hasta: Annotated[datetime | None, Query()] = None,
    limite: Annotated[int, Query(ge=1, le=500)] = 100,
) -> list[RegistroSalida]:
    registros = auditoria.listar(
        uow,
        establecimiento_id=establecimiento_id,
        entidad=entidad,
        accion=accion,
        usuario_id=usuario_id,
        desde=desde,
        hasta=hasta,
        limite=limite,
    )
    return [_salida(registro) for registro in registros]
