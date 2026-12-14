"""Cálculo de logro de una evaluación (T3.4)."""

from __future__ import annotations

from prismapme.errores import DatosInvalidos


def calcular_porcentaje_logro(puntaje_total: int, puntaje_maximo: int) -> float:
    """Porcentaje de logro con dos decimales, calculado en dominio."""
    if puntaje_maximo <= 0:
        raise DatosInvalidos("El puntaje máximo debe ser mayor que cero.")
    if puntaje_total < 0 or puntaje_total > puntaje_maximo:
        raise DatosInvalidos("El puntaje total debe estar entre 0 y el máximo.")
    return round(puntaje_total * 100 / puntaje_maximo, 2)
