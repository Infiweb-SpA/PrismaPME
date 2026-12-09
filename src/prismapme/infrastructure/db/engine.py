"""Motor y sesiones de base de datos.

Los pragmas de SQLite se aplican en cada conexión, no en el archivo: si se
aplicaran una sola vez, una conexión nueva del pool podría quedar sin claves
foráneas activas.
"""

from __future__ import annotations

from typing import Any

from sqlalchemy import Engine, create_engine, event
from sqlalchemy.orm import Session, sessionmaker

PRAGMAS_SQLITE = (
    # WAL permite lecturas concurrentes mientras hay un escritor.
    "PRAGMA journal_mode=WAL",
    # Sin esto SQLite ignora las claves foráneas.
    "PRAGMA foreign_keys=ON",
    # Si otro proceso escribe, esperar en vez de fallar de inmediato.
    "PRAGMA busy_timeout=5000",
    # Con WAL, NORMAL es seguro y mucho más rápido que FULL.
    "PRAGMA synchronous=NORMAL",
)


def es_sqlite(url: str) -> bool:
    return url.startswith("sqlite")


def _aplicar_pragmas(dbapi_connection: Any, _registro: Any) -> None:
    cursor = dbapi_connection.cursor()
    try:
        for pragma in PRAGMAS_SQLITE:
            cursor.execute(pragma)
    finally:
        cursor.close()


def crear_motor(url: str, *, echo: bool = False) -> Engine:
    """Crea el motor con la configuración correcta para el motor indicado."""
    opciones: dict[str, Any] = {"echo": echo, "pool_pre_ping": True}
    if es_sqlite(url):
        # FastAPI atiende peticiones en hilos distintos al que abre la conexión.
        opciones["connect_args"] = {"check_same_thread": False}

    motor = create_engine(url, **opciones)
    if es_sqlite(url):
        event.listen(motor, "connect", _aplicar_pragmas)
    return motor


def crear_fabrica_de_sesiones(motor: Engine) -> sessionmaker[Session]:
    return sessionmaker(bind=motor, autoflush=False, expire_on_commit=False)
