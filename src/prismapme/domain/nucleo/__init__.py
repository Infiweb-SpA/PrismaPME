"""Dominio del núcleo: establecimientos, año escolar y RUT."""

from prismapme.domain.nucleo.estados import EstadoAnioEscolar
from prismapme.domain.nucleo.reglas import exigir_editable, exigir_transicion, puede_transicionar
from prismapme.domain.nucleo.rut import (
    calcular_dv,
    formatear_rut,
    limpiar_rut,
    normalizar_rut,
    validar_rut,
)

__all__ = [
    "EstadoAnioEscolar",
    "calcular_dv",
    "exigir_editable",
    "exigir_transicion",
    "formatear_rut",
    "limpiar_rut",
    "normalizar_rut",
    "puede_transicionar",
    "validar_rut",
]
