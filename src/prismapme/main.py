"""App factory de PrismaPME.

Se construye la aplicación con una factory para que las pruebas puedan crear
instancias aisladas con su propia configuración, y para que ``uvicorn``
encuentre ``prismapme.main:app``.
"""

from __future__ import annotations

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from sqlalchemy import Engine

from prismapme.config import Settings, get_settings
from prismapme.infrastructure.db.engine import crear_fabrica_de_sesiones, crear_motor
from prismapme.interfaces.api.limites import Limitador
from prismapme.interfaces.api.middleware import RequestContextMiddleware
from prismapme.interfaces.api.problems import register_exception_handlers
from prismapme.interfaces.api.router import api_router, system_router
from prismapme.logging_config import configure_logging

logger = logging.getLogger("prismapme")


def create_app(settings: Settings | None = None) -> FastAPI:
    """Crea la aplicación con la configuración indicada."""
    configuracion = settings or get_settings()
    configure_logging(configuracion)

    motor = crear_motor(configuracion.database_url)

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        logger.info(
            "inicio de la aplicacion",
            extra={"path": configuracion.environment.value},
        )
        try:
            yield
        finally:
            motor.dispose()
            logger.info("cierre de la aplicacion")

    app = FastAPI(
        title=configuracion.app_name,
        version=configuracion.app_version,
        description="ERP de gestión PME y acompañamiento escolar.",
        lifespan=lifespan,
        # En producción la documentación interactiva se expone solo si se decide.
        docs_url="/docs" if configuracion.debug else None,
        redoc_url=None,
        openapi_url="/openapi.json" if configuracion.debug else None,
    )

    # Estado compartido por las dependencias de los routers.
    app.state.motor = motor
    app.state.fabrica_sesiones = crear_fabrica_de_sesiones(motor)
    # Limitadores por instancia: en pruebas cada app tiene su propio contador.
    app.state.limitador_publico = Limitador(maximo=30, ventana_segundos=60)
    app.state.limitador_login = Limitador(
        maximo=configuracion.intentos_login_por_minuto, ventana_segundos=60
    )

    register_exception_handlers(app)
    app.add_middleware(RequestContextMiddleware)

    app.include_router(system_router)
    app.include_router(api_router, prefix=configuracion.api_prefix)

    return app


def motor_de(app: FastAPI) -> Engine:
    """Acceso tipado al motor, para pruebas y herramientas."""
    motor: Engine = app.state.motor
    return motor


app = create_app()
