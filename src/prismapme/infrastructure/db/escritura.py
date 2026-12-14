"""Escritura segura en SQLite (ADR-010).

SQLite admite un solo escritor. Con WAL, `busy_timeout` y transacciones cortas
alcanza para la operación normal, pero una ráfaga (un curso firmando a la vez)
puede devolver `database is locked` antes de que el timeout haga efecto.

Mitigación adoptada: reintentar la **transacción completa** con espera
exponencial. Se reintenta la transacción y no la sentencia suelta, porque tras
un bloqueo la sesión queda inutilizable hasta el rollback.

No se usa una cola en memoria: perdería firmas si el proceso se cae y el
volumen medido no lo justifica. Si la prueba de carga dejara de cumplir, el
siguiente paso sería una tabla de cola persistente, no un `Queue` en memoria.
"""

from __future__ import annotations

import time
from collections.abc import Callable
from typing import TypeVar

from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session, sessionmaker

from prismapme.infrastructure.db.unit_of_work import UnitOfWork

T = TypeVar("T")

INTENTOS_POR_DEFECTO = 5
ESPERA_BASE_SEGUNDOS = 0.05


def _es_bloqueo(error: OperationalError) -> bool:
    texto = str(error).lower()
    return "locked" in texto or "busy" in texto


def en_transaccion(
    fabrica: sessionmaker[Session],
    operacion: Callable[[UnitOfWork], T],
    *,
    intentos: int = INTENTOS_POR_DEFECTO,
    espera_base: float = ESPERA_BASE_SEGUNDOS,
) -> T:
    """Ejecuta `operacion` en una transacción, reintentando si la base está ocupada."""
    for intento in range(intentos):
        try:
            with UnitOfWork(fabrica) as uow:
                return operacion(uow)
        except OperationalError as error:
            if intento == intentos - 1 or not _es_bloqueo(error):
                raise
            time.sleep(espera_base * (2**intento))

    raise RuntimeError("No se pudo completar la transacción")  # pragma: no cover
