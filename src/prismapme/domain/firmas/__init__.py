"""Firma como evidencia interna (F1.7, ADR-005).

El sistema no es un prestador de servicios de certificación: la firma deja un
rastro verificable de **quién** firmó, **cuándo** y **desde dónde**, no una firma
electrónica avanzada con validez legal externa.
"""

from __future__ import annotations

from enum import StrEnum


class MetodoFirma(StrEnum):
    """Cómo se recogió la firma."""

    PANTALLA = "PANTALLA"
    ENLACE = "ENLACE"


TEXTO_ALCANCE_FIRMA = (
    "Tu firma queda registrada como evidencia interna: quién firmó, cuándo y "
    "desde qué dispositivo. No es una firma electrónica avanzada con validez "
    "legal externa."
)
