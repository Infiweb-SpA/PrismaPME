"""Huella SHA-256 canónica de una firma (F1.7).

La carga se serializa como JSON con claves ordenadas y sin espacios para que el
mismo contenido produzca siempre el mismo hash. ``version`` permite evolucionar
el formato sin invalidar las evidencias ya emitidas: la verificación usa la
versión guardada en la propia evidencia.

La carga incluye datos del registro y de la actividad (nombre, título) además
de los campos propios de la evidencia: así, alterar el registro original también
rompe la verificación.
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Mapping
from datetime import UTC, datetime
from typing import Any

VERSION_HUELLA = "1"


def momento_en_texto(momento: datetime) -> str:
    """UTC con microsegundos y sufijo ``Z``: texto estable tras pasar por SQLite."""
    return (
        momento.astimezone(UTC)
        .isoformat(timespec="microseconds")
        .replace("+00:00", "Z")
    )


def construir_carga(
    *,
    version: str,
    evidencia_id: str,
    registro_id: str,
    sesion_id: str,
    establecimiento_id: str,
    anio_escolar_id: str,
    tipo: str,
    titulo: str,
    run: str,
    nombre: str,
    metodo: str,
    ip: str | None,
    dispositivo: str,
    token_hash: str,
    firmado_en: datetime,
) -> dict[str, Any]:
    """Contenido exacto que se firma con SHA-256."""
    return {
        "version": version,
        "evidencia_id": evidencia_id,
        "registro_id": registro_id,
        "sesion_id": sesion_id,
        "establecimiento_id": establecimiento_id,
        "anio_escolar_id": anio_escolar_id,
        "tipo": tipo,
        "titulo": titulo,
        "run": run,
        "nombre": nombre,
        "metodo": metodo,
        "ip": ip or "",
        "dispositivo": dispositivo,
        "token_hash": token_hash,
        "firmado_en": momento_en_texto(firmado_en),
    }


def calcular_huella(carga: Mapping[str, Any]) -> str:
    """SHA-256 hexadecimal de la carga canónica."""
    texto = json.dumps(carga, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(texto.encode("utf-8")).hexdigest()
