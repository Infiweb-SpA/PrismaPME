"""Pruebas de las reglas del ciclo anual (dominio puro)."""

from __future__ import annotations

import pytest

from prismapme.domain.nucleo.estados import EstadoAnioEscolar
from prismapme.domain.nucleo.reglas import (
    exigir_editable,
    exigir_transicion,
    puede_transicionar,
)
from prismapme.errores import Conflicto


def test_transiciones_permitidas() -> None:
    assert puede_transicionar(EstadoAnioEscolar.PLANIFICACION, EstadoAnioEscolar.ACTIVO)
    assert puede_transicionar(EstadoAnioEscolar.ACTIVO, EstadoAnioEscolar.CERRADO)


@pytest.mark.parametrize(
    ("desde", "hacia"),
    [
        (EstadoAnioEscolar.PLANIFICACION, EstadoAnioEscolar.CERRADO),
        (EstadoAnioEscolar.ACTIVO, EstadoAnioEscolar.PLANIFICACION),
        (EstadoAnioEscolar.CERRADO, EstadoAnioEscolar.ACTIVO),
        (EstadoAnioEscolar.CERRADO, EstadoAnioEscolar.PLANIFICACION),
    ],
)
def test_transiciones_prohibidas(desde: EstadoAnioEscolar, hacia: EstadoAnioEscolar) -> None:
    assert not puede_transicionar(desde, hacia)
    with pytest.raises(Conflicto):
        exigir_transicion(desde, hacia)


def test_un_anio_cerrado_es_de_solo_lectura() -> None:
    with pytest.raises(Conflicto, match="solo lectura"):
        exigir_editable(EstadoAnioEscolar.CERRADO)

    exigir_editable(EstadoAnioEscolar.PLANIFICACION)
    exigir_editable(EstadoAnioEscolar.ACTIVO)
