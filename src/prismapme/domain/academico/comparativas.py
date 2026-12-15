"""Funciones puras de las comparativas académicas (T4.3).

Los cortes de logro se definen sobre la escala 0..100 del DIA:
bajo (< 50), medio (50 a 69,99) y alto (>= 70).
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from enum import StrEnum

from prismapme.domain.academico.dia import HitoDia

UMBRAL_BAJO = 50.0
UMBRAL_ALTO = 70.0


class Tendencia(StrEnum):
    MEJORA = "MEJORA"
    ESTABLE = "ESTABLE"
    DESCENSO = "DESCENSO"
    SIN_DATOS = "SIN_DATOS"


@dataclass(frozen=True)
class ResumenEstadistico:
    cantidad: int
    promedio: float | None
    minimo: float | None
    maximo: float | None


@dataclass(frozen=True)
class DistribucionLogros:
    bajo: int
    medio: int
    alto: int

    @property
    def total(self) -> int:
        return self.bajo + self.medio + self.alto


@dataclass(frozen=True)
class TramoHito:
    desde: HitoDia
    hasta: HitoDia
    variacion: float | None
    tendencia: Tendencia


def resumir(valores: Sequence[float | None]) -> ResumenEstadistico:
    """Promedio, mínimo y máximo de los valores presentes, redondeados a 2 decimales."""
    limpios = [float(valor) for valor in valores if valor is not None]
    if not limpios:
        return ResumenEstadistico(
            cantidad=0, promedio=None, minimo=None, maximo=None
        )
    promedio = round(sum(limpios) / len(limpios), 2)
    return ResumenEstadistico(
        cantidad=len(limpios),
        promedio=promedio,
        minimo=round(min(limpios), 2),
        maximo=round(max(limpios), 2),
    )


def distribucion_logros(valores: Sequence[float | None]) -> DistribucionLogros:
    """Cuenta valores en los tramos bajo, medio y alto de la escala 0..100."""
    bajo = medio = alto = 0
    for valor in valores:
        if valor is None:
            continue
        if valor < UMBRAL_BAJO:
            bajo += 1
        elif valor < UMBRAL_ALTO:
            medio += 1
        else:
            alto += 1
    return DistribucionLogros(bajo=bajo, medio=medio, alto=alto)


def calcular_variacion(
    desde: float | None, hasta: float | None
) -> float | None:
    if desde is None or hasta is None:
        return None
    return round(hasta - desde, 2)


def clasificar_tendencia(variacion: float | None) -> Tendencia:
    if variacion is None:
        return Tendencia.SIN_DATOS
    if variacion > 0:
        return Tendencia.MEJORA
    if variacion < 0:
        return Tendencia.DESCENSO
    return Tendencia.ESTABLE


def calcular_tramos(
    puntajes_por_hito: Mapping[HitoDia, float | None],
) -> list[TramoHito]:
    """Compara hitos consecutivos (inicial -> intermedio -> final)."""
    hitos = list(HitoDia)
    tramos: list[TramoHito] = []
    for indice in range(len(hitos) - 1):
        desde = hitos[indice]
        hasta = hitos[indice + 1]
        variacion = calcular_variacion(
            puntajes_por_hito.get(desde), puntajes_por_hito.get(hasta)
        )
        tramos.append(
            TramoHito(
                desde=desde,
                hasta=hasta,
                variacion=variacion,
                tendencia=clasificar_tendencia(variacion),
            )
        )
    return tramos
