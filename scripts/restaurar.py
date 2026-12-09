#!/usr/bin/env python
"""Restaura un respaldo verificado.

Uso:
    python scripts/restaurar.py respaldos/prismapme-20261209-153000.sqlite3
    python scripts/restaurar.py <respaldo> --destino ./prismapme.sqlite3 --forzar

Detén la API antes de restaurar sobre la base en uso.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from prismapme.config import get_settings
from prismapme.infrastructure.db.respaldos import ErrorRespaldo, restaurar, ruta_desde_url


def main() -> int:
    parser = argparse.ArgumentParser(description="Restaura un respaldo de PrismaPME.")
    parser.add_argument("respaldo", help="Archivo .sqlite3 a restaurar.")
    parser.add_argument(
        "--destino",
        help="Ruta de la base destino; por defecto la de PRISMAPME_DATABASE_URL.",
    )
    parser.add_argument(
        "--forzar",
        action="store_true",
        help="Sobrescribe la base existente (se pierden los datos actuales).",
    )
    argumentos = parser.parse_args()

    destino = (
        Path(argumentos.destino)
        if argumentos.destino
        else ruta_desde_url(get_settings().database_url)
    )

    try:
        resultado = restaurar(Path(argumentos.respaldo), destino, forzar=argumentos.forzar)
    except ErrorRespaldo as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1

    print(f"Restaurado en: {resultado}")
    print("Arranca la API y verifica /health y los datos antes de seguir.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
