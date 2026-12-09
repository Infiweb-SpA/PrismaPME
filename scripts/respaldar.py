#!/usr/bin/env python
"""Respaldo en caliente de la base SQLite.

Uso:
    python scripts/respaldar.py
    python scripts/respaldar.py --destino D:\\respaldos --conservar 30
    python scripts/respaldar.py --url sqlite:///./otra.sqlite3
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from prismapme.config import get_settings
from prismapme.infrastructure.db.respaldos import ErrorRespaldo, respaldar, ruta_desde_url


def main() -> int:
    parser = argparse.ArgumentParser(description="Respalda la base SQLite con verificación.")
    parser.add_argument("--url", help="URL de la base; por defecto PRISMAPME_DATABASE_URL.")
    parser.add_argument("--destino", default="respaldos", help="Carpeta de respaldos.")
    parser.add_argument(
        "--conservar",
        type=int,
        default=14,
        help="Cuántos respaldos mantener (0 borra todos los anteriores).",
    )
    argumentos = parser.parse_args()

    url = argumentos.url or get_settings().database_url

    try:
        origen = ruta_desde_url(url)
        resultado = respaldar(origen, Path(argumentos.destino), conservar=argumentos.conservar)
    except ErrorRespaldo as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1

    print(f"Respaldo: {resultado.ruta}")
    print(f"Checksum: {resultado.checksum}")
    print(f"Tamaño:   {resultado.bytes / 1024:.1f} KiB")
    print(f"Tablas:   {', '.join(resultado.tablas) or '(ninguna)'}")
    if resultado.eliminados:
        print(f"Podados:  {len(resultado.eliminados)} respaldos antiguos")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
