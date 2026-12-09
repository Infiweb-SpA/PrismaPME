"""Logging estructurado.

En desarrollo se usa formato legible (``text``); en servidor, ``json`` para que
cada línea sea un objeto recolectable. El logger no depende de FastAPI.
"""

from __future__ import annotations

import json
import logging
import sys
from datetime import UTC, datetime
from typing import Any

from prismapme.config import LogFormat, Settings

_CAMPOS_CORRELACION = (
    "request_id",
    "method",
    "path",
    "status_code",
    "duration_ms",
)


class JsonFormatter(logging.Formatter):
    """Una línea JSON por evento, con campos de correlación si existen."""

    def format(self, record: logging.LogRecord) -> str:
        evento: dict[str, Any] = {
            "ts": datetime.fromtimestamp(record.created, tz=UTC).isoformat(
                timespec="milliseconds"
            ),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        for campo in _CAMPOS_CORRELACION:
            if hasattr(record, campo):
                evento[campo] = getattr(record, campo)
        if record.exc_info:
            evento["exception"] = self.formatException(record.exc_info)
        return json.dumps(evento, ensure_ascii=False)


def configure_logging(settings: Settings) -> None:
    """Configura el logger raíz. Idempotente: se puede llamar por cada app."""
    nivel = logging.getLevelName(settings.log_level.upper())
    if not isinstance(nivel, int):
        nivel = logging.INFO

    handler = logging.StreamHandler(sys.stdout)
    if settings.log_format is LogFormat.JSON:
        handler.setFormatter(JsonFormatter())
    else:
        handler.setFormatter(
            logging.Formatter("%(asctime)s %(levelname)-8s %(name)s :: %(message)s")
        )

    root = logging.getLogger()
    root.handlers.clear()
    root.addHandler(handler)
    root.setLevel(nivel)

    # uvicorn escribe por su cuenta; se alinea con el mismo handler.
    for nombre in ("uvicorn", "uvicorn.error", "uvicorn.access"):
        logger = logging.getLogger(nombre)
        logger.handlers.clear()
        logger.propagate = True
