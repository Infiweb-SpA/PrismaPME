"""Entorno de Alembic para PrismaPME.

- La URL sale de ``PRISMAPME_DATABASE_URL`` o de ``sqlalchemy.url``, nunca de
  un valor versionado.
- ``render_as_batch`` permite alterar tablas en SQLite (que no soporta ALTER
  completo); en Postgres no cambia nada.
- El motor se crea con ``crear_motor`` para que la migración corra con los
  mismos pragmas que la aplicación (WAL, claves foráneas).
"""

from __future__ import annotations

import os

from alembic import context

from prismapme.infrastructure.db import models  # noqa: F401  (registra las tablas)
from prismapme.infrastructure.db.base import Base
from prismapme.infrastructure.db.engine import crear_motor

config = context.config
target_metadata = Base.metadata


def render_item(tipo: str, objeto: object, autogen_context: object) -> str | bool:
    """Renderiza tipos propios como su implementación, sin imports frágiles.

    Sin esto, Alembic escribe ``prismapme.infrastructure.db.types.FechaHoraUTC()``
    sin importar el módulo y la migración falla al ejecutarse.
    """
    if tipo == "type" and type(objeto).__module__.startswith("prismapme."):
        autogen_context.imports.add(  # type: ignore[attr-defined]
            "from prismapme.infrastructure.db import types as db_types"
        )
        return f"db_types.{type(objeto).__name__}()"
    return False


def _url() -> str:
    configurada = config.get_main_option("sqlalchemy.url") or ""
    url = configurada or os.environ.get("PRISMAPME_DATABASE_URL", "")
    if not url:
        raise RuntimeError(
            "Falta la URL de la base de datos: define PRISMAPME_DATABASE_URL "
            "o pasa sqlalchemy.url."
        )
    return url


def run_migrations_offline() -> None:
    """Genera el SQL sin conectarse (útil para revisión y auditoría)."""
    context.configure(
        url=_url(),
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        render_as_batch=True,
        compare_type=True,
        render_item=render_item,
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    motor = crear_motor(_url())
    with motor.connect() as conexion:
        context.configure(
            connection=conexion,
            target_metadata=target_metadata,
            render_as_batch=True,
            compare_type=True,
            render_item=render_item,
        )
        with context.begin_transaction():
            context.run_migrations()
    motor.dispose()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
