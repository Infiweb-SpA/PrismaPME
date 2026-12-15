"""Reglas de los 3 hitos anuales DIA (T4.2).

Los puntajes del DIA se expresan en una escala común de 0 a 100 para poder
comparar cortes (inicial, intermedio, final). Un resultado puede traer un
puntaje global, puntajes por indicador o ambos.
"""

from __future__ import annotations

from collections.abc import Sequence
from enum import StrEnum
from math import isfinite

from prismapme.errores import DatosInvalidos


class HitoDia(StrEnum):
    INICIAL = "INICIAL"
    INTERMEDIO = "INTERMEDIO"
    FINAL = "FINAL"


PUNTAJE_MINIMO = 0.0
PUNTAJE_MAXIMO = 100.0
LARGO_MAXIMO_INDICADOR = 120
MAXIMO_INDICADORES = 20


def validar_puntaje(valor: float | None, *, campo: str = "puntaje") -> float | None:
    """Valida un puntaje opcional en la escala 0..100 y lo redondea a 2 decimales."""
    if valor is None:
        return None
    if not isfinite(valor):
        raise DatosInvalidos(f"El campo '{campo}' debe ser un número finito.")
    if valor < PUNTAJE_MINIMO or valor > PUNTAJE_MAXIMO:
        raise DatosInvalidos(
            f"El campo '{campo}' debe estar entre {PUNTAJE_MINIMO:g} y "
            f"{PUNTAJE_MAXIMO:g}."
        )
    return round(float(valor), 2)


def normalizar_indicadores(
    indicadores: Sequence[tuple[str, float]],
) -> list[tuple[str, float]]:
    """Normaliza nombres y valida puntajes y duplicados por indicador."""
    if len(indicadores) > MAXIMO_INDICADORES:
        raise DatosInvalidos(
            f"Un resultado DIA no puede superar {MAXIMO_INDICADORES} indicadores."
        )
    vistos: set[str] = set()
    normalizados: list[tuple[str, float]] = []
    for nombre_crudo, puntaje_crudo in indicadores:
        nombre = " ".join(str(nombre_crudo or "").split())
        if not nombre:
            raise DatosInvalidos("El nombre del indicador no puede estar vacío.")
        if len(nombre) > LARGO_MAXIMO_INDICADOR:
            raise DatosInvalidos(
                "El nombre del indicador no puede superar "
                f"{LARGO_MAXIMO_INDICADOR} caracteres."
            )
        clave = nombre.casefold()
        if clave in vistos:
            raise DatosInvalidos(f"El indicador '{nombre}' está repetido.")
        vistos.add(clave)
        if puntaje_crudo is None:
            raise DatosInvalidos(f"Falta el puntaje del indicador '{nombre}'.")
        puntaje = validar_puntaje(
            puntaje_crudo, campo=f"puntaje del indicador '{nombre}'"
        )
        assert puntaje is not None
        normalizados.append((nombre, puntaje))
    return normalizados


def validar_contenido(
    *,
    puntaje_global: float | None,
    indicadores: Sequence[tuple[str, float]],
) -> None:
    """Exige al menos un puntaje global o un indicador."""
    if puntaje_global is None and not indicadores:
        raise DatosInvalidos(
            "Indica un puntaje global o al menos un indicador DIA."
        )
