"""Middleware transversal de las interfaces HTTP."""

from __future__ import annotations

import logging
import time
from collections.abc import Awaitable, Callable
from uuid import uuid4

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response

from prismapme.interfaces.api.problems import CABECERA_REQUEST_ID

logger = logging.getLogger("prismapme.acceso")


class RequestContextMiddleware(BaseHTTPMiddleware):
    """Asigna un identificador a cada petición y la deja en el log de acceso.

    Si el cliente envía ``X-Request-ID`` se respeta; si no, se genera.
    El identificador se devuelve en la respuesta y se incluye en los errores,
    de modo que un usuario pueda reportarlo y encontrarlo en el log.
    """

    async def dispatch(
        self,
        request: Request,
        call_next: Callable[[Request], Awaitable[Response]],
    ) -> Response:
        identificador = request.headers.get(CABECERA_REQUEST_ID) or uuid4().hex
        request.state.request_id = identificador

        inicio = time.perf_counter()
        response = await call_next(request)
        duracion = (time.perf_counter() - inicio) * 1000

        response.headers[CABECERA_REQUEST_ID] = identificador
        # La API solo devuelve JSON: nada de scripts, marcos ni referentes.
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "no-referrer")
        response.headers.setdefault(
            "Content-Security-Policy", "default-src 'none'; frame-ancestors 'none'"
        )
        logger.info(
            "peticion",
            extra={
                "request_id": identificador,
                "method": request.method,
                "path": request.url.path,
                "status_code": response.status_code,
                "duration_ms": round(duracion, 2),
            },
        )
        return response
