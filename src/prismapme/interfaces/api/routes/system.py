"""Endpoints de sistema: salud y versión.

No requieren autenticación y no tocan la base de datos. Sirven para el
monitoreo del servicio en ambos modos de despliegue.
"""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from prismapme.config import Environment, Settings, get_settings

router = APIRouter(tags=["sistema"])

Configuracion = Annotated[Settings, Depends(get_settings)]


class EstadoSalud(BaseModel):
    status: str = Field(description="ok si el proceso responde.")
    app: str
    version: str
    environment: Environment


class VersionInfo(BaseModel):
    name: str
    version: str
    environment: Environment


@router.get(
    "/health",
    response_model=EstadoSalud,
    summary="Estado del servicio",
    description="Verificación liviana: el proceso está vivo y configurado.",
)
async def health(settings: Configuracion) -> EstadoSalud:
    return EstadoSalud(
        status="ok",
        app=settings.app_name,
        version=settings.app_version,
        environment=settings.environment,
    )


@router.get(
    "/version",
    response_model=VersionInfo,
    summary="Versión desplegada",
)
async def version(settings: Configuracion) -> VersionInfo:
    return VersionInfo(
        name=settings.app_name,
        version=settings.app_version,
        environment=settings.environment,
    )
