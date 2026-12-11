"""Estados del ciclo anual (ADR-002).

Viven en el dominio porque son regla de negocio, no un detalle de persistencia.
"""

from __future__ import annotations

from enum import StrEnum


class EstadoAnioEscolar(StrEnum):
    PLANIFICACION = "PLANIFICACION"
    ACTIVO = "ACTIVO"
    CERRADO = "CERRADO"
