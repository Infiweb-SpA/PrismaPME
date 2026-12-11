"""Errores uniformes en formato Problem Details (RFC 9457, antes RFC 7807).

Toda respuesta de error tiene la misma forma:

    {
      "type": "about:blank",
      "title": "No encontrado",
      "status": 404,
      "detail": "Ruta no encontrada.",
      "instance": "/ruta",
      "request_id": "…"
    }

Regla de seguridad: en un error 500 nunca se expone el mensaje de la excepción
ni la traza. El identificador de la petición permite encontrarla en el log.
"""

from __future__ import annotations

import logging
from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from prismapme.errores import ErrorPrisma

logger = logging.getLogger(__name__)

CABECERA_REQUEST_ID = "X-Request-ID"
TIPO_PROBLEMA = "https://prismapme.local/errores/"


def _request_id(request: Request) -> str | None:
    return getattr(request.state, "request_id", None)


def problem_response(
    request: Request,
    *,
    status: int,
    title: str,
    detail: str,
    tipo: str = "about:blank",
    extra: dict[str, Any] | None = None,
) -> JSONResponse:
    cuerpo: dict[str, Any] = {
        "type": tipo,
        "title": title,
        "status": status,
        "detail": detail,
        "instance": request.url.path,
    }
    identificador = _request_id(request)
    if identificador:
        cuerpo["request_id"] = identificador
    if extra:
        cuerpo.update(extra)

    return JSONResponse(
        status_code=status,
        content=cuerpo,
        media_type="application/problem+json",
        # El handler de error 500 corre por fuera del middleware, así que la
        # cabecera se repite aquí para que toda respuesta de error la lleve.
        headers={CABECERA_REQUEST_ID: identificador} if identificador else None,
    )


def register_exception_handlers(app: FastAPI) -> None:
    """Registra los handlers. Se llama desde la app factory."""

    @app.exception_handler(StarletteHTTPException)
    async def http_exception_handler(
        request: Request, exc: StarletteHTTPException
    ) -> JSONResponse:
        detalle = exc.detail if isinstance(exc.detail, str) else "Error en la petición."
        return problem_response(
            request,
            status=exc.status_code,
            title=_titulo(exc.status_code),
            detail=detalle,
        )

    @app.exception_handler(RequestValidationError)
    async def validation_exception_handler(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        errores = [
            {
                "campo": ".".join(str(parte) for parte in error.get("loc", ())),
                "mensaje": error.get("msg", ""),
                "tipo": error.get("type", ""),
            }
            for error in exc.errors()
        ]
        return problem_response(
            request,
            status=422,
            title="Solicitud inválida",
            detail="Uno o más campos no cumplen el formato esperado.",
            tipo=f"{TIPO_PROBLEMA}validacion",
            extra={"errors": errores},
        )

    @app.exception_handler(ErrorPrisma)
    async def error_negocio_handler(request: Request, exc: ErrorPrisma) -> JSONResponse:
        return problem_response(
            request,
            status=exc.estado_http,
            title=exc.titulo,
            detail=exc.detalle,
            tipo=f"{TIPO_PROBLEMA}negocio",
        )

    @app.exception_handler(Exception)
    async def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
        logger.exception(
            "error no controlado",
            extra={"request_id": _request_id(request), "path": request.url.path},
        )
        return problem_response(
            request,
            status=500,
            title="Error interno",
            detail=(
                "Ocurrió un error no esperado. Contacta al administrador "
                "con el identificador de la petición."
            ),
            tipo=f"{TIPO_PROBLEMA}interno",
        )


_TITULOS = {
    400: "Solicitud inválida",
    401: "No autenticado",
    403: "Acceso denegado",
    404: "No encontrado",
    405: "Método no permitido",
    409: "Conflicto",
    422: "Solicitud inválida",
    429: "Demasiadas solicitudes",
    500: "Error interno",
    503: "Servicio no disponible",
}


def _titulo(status: int) -> str:
    return _TITULOS.get(status, "Error")
