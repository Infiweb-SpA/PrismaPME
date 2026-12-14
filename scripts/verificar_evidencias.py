#!/usr/bin/env python
"""Verifica la integridad de las evidencias de firma (F1.7).

Recalcula la huella SHA-256 de cada evidencia y la compara con la guardada.
Devuelve código 1 si alguna quedó alterada, para poder usarlo en una revisión
manual o en un job programado.

Uso:
    python scripts/verificar_evidencias.py
    python scripts/verificar_evidencias.py --establecimiento <uuid>
    python scripts/verificar_evidencias.py --sesion <uuid>
    python scripts/verificar_evidencias.py --url sqlite:///./otra.sqlite3
"""

from __future__ import annotations

import argparse
import sys

from sqlalchemy.exc import OperationalError

from prismapme.application import evidencias
from prismapme.config import get_settings
from prismapme.infrastructure.db.engine import crear_fabrica_de_sesiones, crear_motor
from prismapme.infrastructure.db.unit_of_work import UnitOfWork


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Verifica la huella SHA-256 de las evidencias de firma."
    )
    parser.add_argument("--url", help="URL de la base; por defecto PRISMAPME_DATABASE_URL.")
    parser.add_argument(
        "--establecimiento", help="Limita la revisión a un establecimiento."
    )
    parser.add_argument("--sesion", help="Limita la revisión a una actividad concreta.")
    argumentos = parser.parse_args()

    url = argumentos.url or get_settings().database_url
    motor = crear_motor(url)
    try:
        with UnitOfWork(crear_fabrica_de_sesiones(motor)) as uow:
            verificaciones = evidencias.listar_todas(
                uow,
                establecimiento_id=argumentos.establecimiento,
                sesion_id=argumentos.sesion,
            )
    except OperationalError as error:
        print(
            "No se pudo verificar: el esquema no existe. "
            "Ejecuta antes 'alembic upgrade head'.",
            file=sys.stderr,
        )
        print(f"Detalle: {error}", file=sys.stderr)
        return 1
    finally:
        motor.dispose()

    alteradas = [verificacion for verificacion in verificaciones if not verificacion.integra]

    print(f"Evidencias revisadas: {len(verificaciones)}")
    print(f"Alteradas:            {len(alteradas)}")

    for verificacion in alteradas:
        evidencia = verificacion.evidencia
        print(
            f"  {evidencia.id}  run={evidencia.run}  "
            f"firmado_en={evidencia.firmado_en.isoformat()}  "
            f"hash={evidencia.hash_sha256}"
        )

    if alteradas:
        print("\nHay evidencias que no coinciden con su huella original.")
        return 1

    print("\nTodas las evidencias coinciden con su huella.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
