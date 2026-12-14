"""Endpoints públicos (sin autenticación).

Pocas operaciones y todas limitadas por IP: consultar la actividad, registrar la
firma y consultar el comprobante de una evidencia. No exponen datos personales
de otras personas: el comprobante se abre por su identificador (UUIDv7), nunca
por el RUN.
"""

from __future__ import annotations

from datetime import datetime

from fastapi import APIRouter, Depends, Request, status
from pydantic import BaseModel, ConfigDict, Field

from prismapme.application import accesos, evidencias
from prismapme.domain.accesos import TipoAcceso
from prismapme.domain.firmas import TEXTO_ALCANCE_FIRMA, MetodoFirma
from prismapme.infrastructure.db.escritura import en_transaccion
from prismapme.infrastructure.db.models import Establecimiento, SesionPublica
from prismapme.infrastructure.db.unit_of_work import UnitOfWork
from prismapme.interfaces.api.dependencias import UowDep, obtener_fabrica
from prismapme.interfaces.api.limites import limitar_publico

router = APIRouter(prefix="/publico", tags=["público"])


class ActividadSalida(BaseModel):
    titulo: str
    tipo: TipoAcceso
    establecimiento: str
    expira_en: datetime
    alcance_firma: str = Field(
        description="Texto que explica el alcance de la firma como evidencia interna."
    )


class RegistroEntrada(BaseModel):
    run: str = Field(min_length=3, max_length=12, examples=["12.345.678-5"])
    nombre: str = Field(min_length=3, max_length=200)


class EvidenciaComprobante(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    hash_sha256: str
    metodo: MetodoFirma
    firmado_en: datetime


class EvidenciaPublicaSalida(EvidenciaComprobante):
    run: str
    titulo: str
    tipo: TipoAcceso
    establecimiento: str
    integra: bool


class RegistroCreadoSalida(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    run: str
    nombre: str
    creado_en: datetime
    evidencia: EvidenciaComprobante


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
        alcance_firma=TEXTO_ALCANCE_FIRMA,
    )


@router.post(
    "/{token}/registros",
    response_model=RegistroCreadoSalida,
    status_code=status.HTTP_201_CREATED,
    summary="Registrar asistencia o firma",
    description=(
        "Una persona por RUN. Si el RUN ya firmó, devuelve 409. La firma deja "
        "una evidencia con huella SHA-256 verificable. La escritura se "
        "reintenta si SQLite está ocupado (ADR-010)."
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

    firma = en_transaccion(obtener_fabrica(request), operacion)
    assert isinstance(firma, accesos.FirmaRegistrada)
    return RegistroCreadoSalida(
        id=firma.registro.id,
        run=firma.registro.run,
        nombre=firma.registro.nombre,
        creado_en=firma.registro.creado_en,
        evidencia=EvidenciaComprobante.model_validate(firma.evidencia),
    )


@router.get(
    "/evidencias/{evidencia_id}",
    response_model=EvidenciaPublicaSalida,
    summary="Consultar y verificar un comprobante de firma",
    description=(
        "Recalcula la huella SHA-256 y responde si la evidencia sigue íntegra. "
        "Se abre con el identificador del comprobante, no con el RUN."
    ),
    dependencies=[Depends(limitar_publico)],
)
def obtener_evidencia(evidencia_id: str, uow: UowDep) -> EvidenciaPublicaSalida:
    verificacion = evidencias.por_id(uow, evidencia_id)
    evidencia = verificacion.evidencia
    sesion = uow.requiere_sesion()
    actividad = sesion.get(SesionPublica, evidencia.sesion_publica_id)
    establecimiento = (
        sesion.get(Establecimiento, evidencia.establecimiento_id)
        if actividad is not None
        else None
    )

    return EvidenciaPublicaSalida(
        id=evidencia.id,
        hash_sha256=evidencia.hash_sha256,
        metodo=evidencia.metodo,
        firmado_en=evidencia.firmado_en,
        run=evidencia.run,
        titulo=actividad.titulo if actividad is not None else "",
        tipo=actividad.tipo if actividad is not None else TipoAcceso.SALIDA,
        establecimiento=establecimiento.nombre if establecimiento else "",
        integra=verificacion.integra,
    )
