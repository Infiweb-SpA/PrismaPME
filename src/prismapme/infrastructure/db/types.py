"""Tipos de columna portables (ADR-009).

Nada aquí puede depender de un dialecto concreto salvo donde se documenta.
"""

from __future__ import annotations

import secrets
import time
import uuid
from collections.abc import Iterator
from datetime import UTC, datetime

from sqlalchemy import DateTime
from sqlalchemy.engine import Dialect
from sqlalchemy.types import TypeDecorator

_contador: Iterator[int] = iter(range(0, 1 << 31))


def nuevo_id() -> str:
    """Genera un identificador UUIDv7 en texto (ADR-003).

    Ordenable por tiempo, lo que mantiene buena localidad de índice. En Python
    3.14 se usa ``uuid.uuid7``; en versiones anteriores se construye el mismo
    formato según RFC 9562 (48 bits de milisegundos + 12 de contador + 62
    aleatorios).
    """
    generador = getattr(uuid, "uuid7", None)
    if generador is not None:
        return str(generador())

    milisegundos = int(time.time() * 1000) & ((1 << 48) - 1)
    contador = next(_contador) & 0x0FFF
    aleatorio = secrets.randbits(62)
    valor = (milisegundos << 80) | (0x7 << 76) | (contador << 64) | (0b10 << 62) | aleatorio
    return str(uuid.UUID(int=valor))


class FechaHoraUTC(TypeDecorator[datetime]):
    """Guarda siempre UTC y devuelve ``datetime`` con zona.

    SQLite no conserva el desplazamiento. Si se guardara un ``datetime`` con
    zona, al leerlo volvería sin zona y las comparaciones entre registros de
    distintos husos serían incorrectas. Aquí se normaliza a UTC sin zona al
    escribir y se reetiqueta como UTC al leer, en cualquier motor.
    """

    impl = DateTime
    cache_ok = True

    def process_bind_param(
        self, value: datetime | None, dialect: Dialect
    ) -> datetime | None:
        if value is None:
            return None
        if value.tzinfo is None:
            raise ValueError("Se requiere una fecha con zona horaria")
        return value.astimezone(UTC).replace(tzinfo=None)

    def process_result_value(
        self, value: datetime | None, dialect: Dialect
    ) -> datetime | None:
        if value is None:
            return None
        if value.tzinfo is None:
            return value.replace(tzinfo=UTC)
        return value.astimezone(UTC)
