"""Pruebas del dominio psicosocial (T5.2)."""

from __future__ import annotations

import pytest

from prismapme.domain.psicosocial import (
    EstadoDerivacion,
    exigir_transicion,
    normalizar_texto_clinico,
    puede_transicionar,
)
from prismapme.errores import Conflicto, DatosInvalidos


def test_transiciones_de_derivacion() -> None:
    assert [estado.value for estado in EstadoDerivacion] == [
        "PENDIENTE",
        "EN_SEGUIMIENTO",
        "CERRADA",
    ]
    assert puede_transicionar(
        EstadoDerivacion.PENDIENTE, EstadoDerivacion.EN_SEGUIMIENTO
    )
    assert puede_transicionar(EstadoDerivacion.PENDIENTE, EstadoDerivacion.CERRADA)
    assert puede_transicionar(
        EstadoDerivacion.EN_SEGUIMIENTO, EstadoDerivacion.CERRADA
    )
    assert not puede_transicionar(
        EstadoDerivacion.EN_SEGUIMIENTO, EstadoDerivacion.PENDIENTE
    )
    assert not puede_transicionar(EstadoDerivacion.CERRADA, EstadoDerivacion.PENDIENTE)
    assert not puede_transicionar(
        EstadoDerivacion.CERRADA, EstadoDerivacion.EN_SEGUIMIENTO
    )

    exigir_transicion(EstadoDerivacion.PENDIENTE, EstadoDerivacion.EN_SEGUIMIENTO)
    with pytest.raises(Conflicto, match="PENDIENTE a PENDIENTE"):
        exigir_transicion(EstadoDerivacion.PENDIENTE, EstadoDerivacion.PENDIENTE)


def test_normalizar_texto_clinico() -> None:
    assert normalizar_texto_clinico(None, campo="x", maximo=10) == ""
    assert (
        normalizar_texto_clinico(
            "  primera   línea  \r\n\r\n segunda \n",
            campo="observaciones",
            maximo=100,
        )
        == "primera línea\n\nsegunda"
    )
    with pytest.raises(DatosInvalidos, match="no puede estar vacío"):
        normalizar_texto_clinico(
            "   ", campo="motivo", maximo=100, obligatorio=True
        )
    with pytest.raises(DatosInvalidos, match="superar 10"):
        normalizar_texto_clinico("x" * 11, campo="motivo", maximo=10)
