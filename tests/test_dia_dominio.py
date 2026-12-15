"""Pruebas de las reglas de los hitos DIA (dominio puro, T4.2)."""

from __future__ import annotations

import math

import pytest

from prismapme.domain.academico.dia import (
    HitoDia,
    normalizar_indicadores,
    validar_contenido,
    validar_puntaje,
)
from prismapme.errores import DatosInvalidos


def test_hitos_dia() -> None:
    assert [hito.value for hito in HitoDia] == ["INICIAL", "INTERMEDIO", "FINAL"]


def test_validar_puntaje() -> None:
    assert validar_puntaje(None) is None
    assert validar_puntaje(0) == 0.0
    assert validar_puntaje(100) == 100.0
    assert validar_puntaje(86.666) == 86.67

    with pytest.raises(DatosInvalidos, match="entre 0 y 100"):
        validar_puntaje(-0.1)
    with pytest.raises(DatosInvalidos, match="entre 0 y 100"):
        validar_puntaje(100.1)
    with pytest.raises(DatosInvalidos, match="finito"):
        validar_puntaje(math.nan)
    with pytest.raises(DatosInvalidos, match="finito"):
        validar_puntaje(math.inf)


def test_normalizar_indicadores() -> None:
    assert normalizar_indicadores(
        [("  Lectura  ", 81.234), ("Matemática", 0)]
    ) == [("Lectura", 81.23), ("Matemática", 0.0)]

    with pytest.raises(DatosInvalidos, match="vacío"):
        normalizar_indicadores([("   ", 50)])
    with pytest.raises(DatosInvalidos, match="superar 120"):
        normalizar_indicadores([("x" * 121, 50)])
    with pytest.raises(DatosInvalidos, match="repetido"):
        normalizar_indicadores([("Lectura", 50), ("lectura", 60)])
    with pytest.raises(DatosInvalidos, match="Falta el puntaje"):
        normalizar_indicadores([("Lectura", None)])  # type: ignore[list-item]
    with pytest.raises(DatosInvalidos, match="20 indicadores"):
        normalizar_indicadores([(f"Indicador {i}", 50) for i in range(21)])


def test_validar_contenido() -> None:
    validar_contenido(puntaje_global=50, indicadores=[])
    validar_contenido(puntaje_global=None, indicadores=[("Lectura", 60)])
    with pytest.raises(DatosInvalidos, match="puntaje global o al menos un indicador"):
        validar_contenido(puntaje_global=None, indicadores=[])
