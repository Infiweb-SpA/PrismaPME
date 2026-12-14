#!/usr/bin/env python
"""Poda tokens vencidos o revocados hace tiempo.

Pensado para un cron diario. Borra:
- refresh tokens expirados o revocados hace más de ``--dias`` (30 por defecto);
- access tokens revocados cuyo vencimiento ya pasó (el JWT se rechaza solo).

Uso:
    python scripts/limpiar_tokens.py
    python scripts/limpiar_tokens.py --dias 90
    python scripts/limpiar_tokens.py --url sqlite:///./otra.sqlite3
"""

from __future__ import annotations

import argparse
import sys

from sqlalchemy.exc import OperationalError

from prismapme.application import auth
from prismapme.config import get_settings
from prismapme.infrastructure.db.engine import crear_fabrica_de_sesiones, crear_motor
from prismapme.infrastructure.db.unit_of_work import UnitOfWork


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Elimina refresh tokens vencidos y access tokens revocados."
    )
    parser.add_argument("--url", help="URL de la base; por defecto PRISMAPME_DATABASE_URL.")
    parser.add_argument(
        "--dias",
        type=int,
        default=auth.RETENCION_DIAS_POR_DEFECTO,
        help="Días que se conservan los tokens revocados para auditar el reuso.",
    )
    argumentos = parser.parse_args()

    url = argumentos.url or get_settings().database_url
    motor = crear_motor(url)
    try:
        with UnitOfWork(crear_fabrica_de_sesiones(motor)) as uow:
            limpieza = auth.limpiar_tokens(uow, retencion_dias=argumentos.dias)
    except OperationalError as error:
        print(
            "No se pudo limpiar: el esquema no existe. "
            "Ejecuta antes 'alembic upgrade head'.",
            file=sys.stderr,
        )
        print(f"Detalle: {error}", file=sys.stderr)
        return 1
    finally:
        motor.dispose()

    print(f"Refresh eliminados: {limpieza.refresh_eliminados}")
    print(f"Access eliminados:  {limpieza.access_eliminados}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
