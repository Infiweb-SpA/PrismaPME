"""Política de credenciales: formato de correo y fortaleza de clave.

Reglas de negocio puras, sin dependencias.
"""

from __future__ import annotations

import re

from prismapme.errores import DatosInvalidos

LARGO_MINIMO_CLAVE = 8
RE_CORREO = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def normalizar_correo(correo: str) -> str:
    return correo.strip().lower()


def validar_correo(correo: str) -> str:
    normalizado = normalizar_correo(correo)
    if not RE_CORREO.match(normalizado):
        raise DatosInvalidos("El correo no tiene un formato válido.")
    return normalizado


def validar_clave(clave: str) -> None:
    if len(clave) < LARGO_MINIMO_CLAVE:
        raise DatosInvalidos(
            f"La clave debe tener al menos {LARGO_MINIMO_CLAVE} caracteres."
        )
