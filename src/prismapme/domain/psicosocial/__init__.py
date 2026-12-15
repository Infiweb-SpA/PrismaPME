"""Dominio psicosocial: estados y validaciones de textos clínicos (T5.2)."""

from __future__ import annotations

from prismapme.domain.psicosocial.reglas import (
    LARGO_MAXIMO_MOTIVO,
    LARGO_MAXIMO_SEGUIMIENTO,
    LARGO_MAXIMO_TEXTO_FICHA,
    TRANSICIONES_DERIVACION,
    EstadoDerivacion,
    exigir_transicion,
    normalizar_texto_clinico,
    puede_transicionar,
)

__all__ = [
    "EstadoDerivacion",
    "LARGO_MAXIMO_MOTIVO",
    "LARGO_MAXIMO_SEGUIMIENTO",
    "LARGO_MAXIMO_TEXTO_FICHA",
    "TRANSICIONES_DERIVACION",
    "exigir_transicion",
    "normalizar_texto_clinico",
    "puede_transicionar",
]
