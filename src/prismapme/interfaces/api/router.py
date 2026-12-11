"""Routers de la API.

``system_router`` va en la raíz (``/health``, ``/version``) porque el monitoreo
no debe depender del prefijo de negocio. Los routers de negocio se agregan a
``api_router`` y se montan bajo ``settings.api_prefix`` (``/api``).
"""

from __future__ import annotations

from fastapi import APIRouter, Depends

from prismapme.interfaces.api.dependencias import usuario_actual
from prismapme.interfaces.api.routes import auth, nucleo, system

system_router = APIRouter()
system_router.include_router(system.router)

api_router = APIRouter()
api_router.include_router(auth.router)
api_router.include_router(nucleo.router, dependencies=[Depends(usuario_actual)])

# Slices de negocio (Fase 1 en adelante):
# api_router.include_router(identity.router)
