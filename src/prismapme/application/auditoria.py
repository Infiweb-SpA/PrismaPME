"""Auditoría: contexto de la petición, registro y consulta.

El registro se hace en la capa de interfaz, justo después de una operación
exitosa, para que el `usuario_id`, la IP y el `X-Request-ID` estén disponibles.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import datetime
from typing import Any

from sqlalchemy import select

from prismapme.infrastructure.db.models import AuditLog
from prismapme.infrastructure.db.unit_of_work import UnitOfWork

LARGO_MAXIMO_DETALLE = 2000


@dataclass(frozen=True)
class Contexto:
    """Quién hizo la acción y desde dónde."""

    usuario_id: str | None = None
    ip: str | None = None
    request_id: str | None = None


def registrar(
    uow: UnitOfWork,
    *,
    contexto: Contexto,
    accion: str,
    entidad: str,
    entidad_id: str | None = None,
    establecimiento_id: str | None = None,
    anio_escolar_id: str | None = None,
    detalle: dict[str, Any] | None = None,
) -> None:
    texto = json.dumps(detalle, ensure_ascii=False, default=str) if detalle else ""
    if len(texto) > LARGO_MAXIMO_DETALLE:
        texto = texto[: LARGO_MAXIMO_DETALLE - 3] + "..."

    uow.requiere_sesion().add(
        AuditLog(
            usuario_id=contexto.usuario_id,
            establecimiento_id=establecimiento_id,
            anio_escolar_id=anio_escolar_id,
            accion=accion,
            entidad=entidad,
            entidad_id=entidad_id,
            detalle=texto,
            ip=contexto.ip,
            request_id=contexto.request_id,
        )
    )
    uow.requiere_sesion().flush()


def listar(
    uow: UnitOfWork,
    *,
    establecimiento_id: str,
    entidad: str | None = None,
    accion: str | None = None,
    usuario_id: str | None = None,
    desde: datetime | None = None,
    hasta: datetime | None = None,
    limite: int = 100,
) -> list[AuditLog]:
    sentencia = (
        select(AuditLog)
        .where(AuditLog.establecimiento_id == establecimiento_id)
        .order_by(AuditLog.creado_en.desc())
        .limit(limite)
    )
    if entidad:
        sentencia = sentencia.where(AuditLog.entidad == entidad)
    if accion:
        sentencia = sentencia.where(AuditLog.accion == accion)
    if usuario_id:
        sentencia = sentencia.where(AuditLog.usuario_id == usuario_id)
    if desde:
        sentencia = sentencia.where(AuditLog.creado_en >= desde)
    if hasta:
        sentencia = sentencia.where(AuditLog.creado_en <= hasta)

    return list(uow.requiere_sesion().scalars(sentencia))
