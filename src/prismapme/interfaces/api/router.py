"""Routers de la API.

``system_router`` va en la raíz (``/health``, ``/version``) porque el monitoreo
no debe depender del prefijo de negocio. Los routers de negocio se agregan a
``api_router`` y se montan bajo ``settings.api_prefix`` (``/api``).
"""

from __future__ import annotations

from fastapi import APIRouter

from prismapme.interfaces.api.routes import (
    auditoria,
    auth,
    nucleo,
    roles,
    system,
    usuarios,
)

system_router = APIRouter()
system_router.include_router(system.router)

api_router = APIRouter()
api_router.include_router(auth.router)
# Cada endpoint de negocio declara su permiso; no hay "autenticado = permitido".
api_router.include_router(nucleo.router)
api_router.include_router(roles.router)
api_router.include_router(usuarios.router)
api_router.include_router(auditoria.router)
