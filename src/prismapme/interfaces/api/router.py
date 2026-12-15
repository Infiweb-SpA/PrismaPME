"""Routers de la API.

``system_router`` va en la raíz (``/health``, ``/version``) porque el monitoreo
no debe depender del prefijo de negocio. Los routers de negocio se agregan a
``api_router`` y se montan bajo ``settings.api_prefix`` (``/api``).
"""

from __future__ import annotations

from fastapi import APIRouter

from prismapme.interfaces.api.routes import (
    academico as rutas_academico,
)
from prismapme.interfaces.api.routes import (
    accesos as rutas_accesos,
)
from prismapme.interfaces.api.routes import (
    alertas as rutas_alertas,
)
from prismapme.interfaces.api.routes import (
    auditoria,
    auth,
    nucleo,
    publico,
    roles,
    system,
    usuarios,
)
from prismapme.interfaces.api.routes import (
    comparativas as rutas_comparativas,
)
from prismapme.interfaces.api.routes import (
    dia as rutas_dia,
)
from prismapme.interfaces.api.routes import (
    evaluaciones as rutas_evaluaciones,
)
from prismapme.interfaces.api.routes import (
    ingesta as rutas_ingesta,
)
from prismapme.interfaces.api.routes import (
    instrumentos as rutas_instrumentos,
)
from prismapme.interfaces.api.routes import (
    planes as rutas_planes,
)
from prismapme.interfaces.api.routes import (
    pme as rutas_pme,
)
from prismapme.interfaces.api.routes import (
    pme_acciones as rutas_pme_acciones,
)
from prismapme.interfaces.api.routes import (
    pme_seleccion as rutas_pme_seleccion,
)
from prismapme.interfaces.api.routes import (
    psicosocial as rutas_psicosocial,
)
from prismapme.interfaces.api.routes import (
    talleres as rutas_talleres,
)

system_router = APIRouter()
system_router.include_router(system.router)

api_router = APIRouter()
api_router.include_router(auth.router)
# Público sin autenticación: otras personas firman con un enlace temporal.
api_router.include_router(publico.router)
# Cada endpoint de negocio declara su permiso; no hay "autenticado = permitido".
api_router.include_router(nucleo.router)
api_router.include_router(roles.router)
api_router.include_router(usuarios.router)
api_router.include_router(auditoria.router)
api_router.include_router(rutas_accesos.router)
api_router.include_router(rutas_academico.router)
api_router.include_router(rutas_pme.router)
api_router.include_router(rutas_pme_seleccion.router)
api_router.include_router(rutas_pme_acciones.router)
api_router.include_router(rutas_planes.router)
api_router.include_router(rutas_talleres.router)
api_router.include_router(rutas_instrumentos.router)
api_router.include_router(rutas_evaluaciones.router)
api_router.include_router(rutas_ingesta.router)
api_router.include_router(rutas_dia.router)
api_router.include_router(rutas_comparativas.router)
api_router.include_router(rutas_alertas.router)
api_router.include_router(rutas_psicosocial.router)
