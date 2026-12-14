"""Endpoints públicos (sin autenticación).

Solo dos operaciones y ambas limitadas por IP: consultar la actividad y
registrar la firma. No exponen datos personales de otras personas.
"""

from __future__ import annotations

from datetime import datetime

from fastapi import APIRouter, Depends, Request, status
from pydantic import BaseModel, Field

from prismapme.application import accesos
from prismapme.domain.accesos import TipoAcceso
from prismapme.infrastructure.db.escritura import en_transaccion
from prismapme.infrastructure.db.models import Establecimiento, RegistroPublico
from prismapme.infrastructure.db.unit_of_work import UnitOfWork
from prismapme.interfaces.api.dependencias import UowDep, obtener_fabrica
from prismapme.interfaces.api.limites import limitar_publico

router = APIRouter(prefix="/publico", tags=["público"])


class ActividadSalida(BaseModel):
    titulo: str
    tipo: TipoAcceso
    establecimiento: str
    expira_en: datetime


class RegistroEntrada(BaseModel):
    run: str = Field(min_length=3, max_length=12, examples=["12.345.678-5"])
    nombre: str = Field(min_length=3, max_length=200)


class RegistroCreadoSalida(BaseModel):
    id: str
    run: str
    nombre: str
    creado_en: datetime


@router.get(
    "/{token}",
    response_model=ActividadSalida,
    summary="Datos de la actividad",
    dependencies=[Depends(limitar_publico)],
)
def obtener_actividad(token: str, uow: UowDep) -> ActividadSalida:
    sesion = accesos.por_token(uow, token)
    establecimiento = uow.requiere_sesion().get(
        Establecimiento, sesion.establecimiento_id
    )
    return ActividadSalida(
        titulo=sesion.titulo,
        tipo=sesion.tipo,
        establecimiento=establecimiento.nombre if establecimiento else "",
        expira_en=sesion.expira_en,
    )


@router.post(
    "/{token}/registros",
    response_model=RegistroCreadoSalida,
    status_code=status.HTTP_201_CREATED,
    summary="Registrar asistencia o firma",
    description=(
        "Una persona por RUN. Si el RUN ya firmó, devuelve 409. "
        "La escritura se reintenta si SQLite está ocupado (ADR-010)."
    ),
    dependencies=[Depends(limitar_publico)],
)
def registrar(
    token: str, datos: RegistroEntrada, request: Request
) -> RegistroCreadoSalida:
    ip = request.client.host if request.client else None
    agente = request.headers.get("user-agent")

    def operacion(uow: UnitOfWork) -> object:
        return accesos.registrar(
            uow,
            token=token,
            run=datos.run,
            nombre=datos.nombre,
            ip=ip,
            user_agent=agente,
        )

    registro = en_transaccion(obtener_fabrica(request), operacion)
    assert isinstance(registro, RegistroPublico)
    return RegistroCreadoSalida(
        id=registro.id,
        run=registro.run,
        nombre=registro.nombre,
        creado_en=registro.creado_en,
    )
