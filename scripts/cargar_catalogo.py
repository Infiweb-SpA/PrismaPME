#!/usr/bin/env python
"""Carga o actualiza el catálogo oficial de estándares indicativos (T2.1).

Es idempotente: sirve para bases creadas antes de la migración `0011` o para
re-aplicar correcciones de enunciados.

Uso:
    python scripts/cargar_catalogo.py
    python scripts/cargar_catalogo.py --url sqlite:///./prisma.sqlite3
"""

from __future__ import annotations

import argparse
import sys

from sqlalchemy.exc import OperationalError

from prismapme.application import pme
from prismapme.config import get_settings
from prismapme.domain.pme import catalogo
from prismapme.infrastructure.db.engine import crear_fabrica_de_sesiones, crear_motor
from prismapme.infrastructure.db.unit_of_work import UnitOfWork


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Carga el catálogo oficial de Estándares Indicativos de Desempeño."
    )
    parser.add_argument("--url", help="URL de la base; por defecto PRISMAPME_DATABASE_URL.")
    argumentos = parser.parse_args()

    catalogo.validar_catalogo()
    url = argumentos.url or get_settings().database_url
    motor = crear_motor(url)
    try:
        with UnitOfWork(crear_fabrica_de_sesiones(motor)) as uow:
            pme.sembrar_catalogo(uow)
    except OperationalError as error:
        print(
            "No se pudo cargar: el esquema no existe. "
            "Ejecuta antes 'alembic upgrade head'.",
            file=sys.stderr,
        )
        print(f"Detalle: {error}", file=sys.stderr)
        return 1
    finally:
        motor.dispose()

    print(
        f"Catálogo cargado: {catalogo.TOTAL_DIMENSIONES} dimensiones, "
        f"{catalogo.TOTAL_SUBDIMENSIONES} subdimensiones, "
        f"{catalogo.TOTAL_ESTANDARES} estándares."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
