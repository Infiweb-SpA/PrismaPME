"""Reglas del ciclo anual (ADR-002).

- Un establecimiento tiene como máximo un año `ACTIVO`.
- Un año `CERRADO` queda en solo lectura.
- No se puede reactivar un año cerrado: se crea uno nuevo.
"""

from __future__ import annotations

from prismapme.domain.nucleo.estados import EstadoAnioEscolar
from prismapme.errores import Conflicto

TRANSICIONES: dict[EstadoAnioEscolar, frozenset[EstadoAnioEscolar]] = {
    EstadoAnioEscolar.PLANIFICACION: frozenset({EstadoAnioEscolar.ACTIVO}),
    EstadoAnioEscolar.ACTIVO: frozenset({EstadoAnioEscolar.CERRADO}),
    EstadoAnioEscolar.CERRADO: frozenset(),
}


def puede_transicionar(desde: EstadoAnioEscolar, hacia: EstadoAnioEscolar) -> bool:
    return hacia in TRANSICIONES[desde]


def exigir_transicion(desde: EstadoAnioEscolar, hacia: EstadoAnioEscolar) -> None:
    if not puede_transicionar(desde, hacia):
        raise Conflicto(
            f"No se puede pasar el año escolar de {desde.value} a {hacia.value}."
        )


def exigir_editable(estado: EstadoAnioEscolar) -> None:
    if estado is EstadoAnioEscolar.CERRADO:
        raise Conflicto(
            "El año escolar está cerrado y es de solo lectura. Crea un año nuevo para continuar."
        )
