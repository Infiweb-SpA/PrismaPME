"""Pruebas del RUT chileno: módulo 11, normalización y formato."""

from __future__ import annotations

import pytest

from prismapme.domain.nucleo.rut import (
    calcular_dv,
    formatear_rut,
    limpiar_rut,
    normalizar_rut,
    validar_rut,
)


def test_calcula_el_digito_verificador() -> None:
    # Secuencia 2,3,4,5,6,7 que se repite desde la derecha (módulo 11 del SII).
    assert calcular_dv("76543210") == "3"
    assert calcular_dv("12345678") == "5"


@pytest.mark.parametrize(
    "rut",
    ["76.543.210-3", "76543210-3", "12.345.678-5", "12345678-5"],
)
def test_acepta_ruts_validos(rut: str) -> None:
    assert validar_rut(rut)


@pytest.mark.parametrize(
    "rut",
    ["76.543.210-8", "12.345.678-9", "12345678-0", "abc", "", "1-9"],
)
def test_rechaza_ruts_invalidos(rut: str) -> None:
    assert not validar_rut(rut)


def test_digito_k() -> None:
    # Se busca un cuerpo real en vez de hardcodear uno: el algoritmo manda.
    cuerpo = next(
        f"{numero:08d}"
        for numero in range(20_000_000, 20_100_000)
        if calcular_dv(f"{numero:08d}") == "K"
    )

    assert validar_rut(f"{cuerpo}-K")
    assert validar_rut(f"{cuerpo}k")
    assert normalizar_rut(f"{cuerpo}k").endswith("-K")


def test_limpia_y_normaliza() -> None:
    assert limpiar_rut(" 12.345.678-5 ") == "123456785"
    assert normalizar_rut("12.345.678-5") == "12345678-5"
    assert normalizar_rut("12345678-5") == "12345678-5"


def test_normalizar_rechaza_formatos_imposibles() -> None:
    for invalido in ("", "a", "123", "abcdefgh-9"):
        with pytest.raises(ValueError):
            normalizar_rut(invalido)


def test_formatea_con_puntos() -> None:
    assert formatear_rut("12345678-5") == "12.345.678-5"
    assert formatear_rut("76543210-3") == "76.543.210-3"
