"""Pruebas del dominio de reglas de alerta (T5.0)."""

from __future__ import annotations

import math

import pytest

from prismapme.domain.alertas import (
    DESTINATARIOS_ALERTA,
    TIPOS_ALERTA,
    DestinatarioAlerta,
    EstadoAlerta,
    OperadorAlerta,
    TipoAlerta,
    construir_mensaje_alerta,
    evaluar_umbral,
    formatear_numero,
    normalizar_descripcion_regla,
    normalizar_nombre_regla,
    sugerencia_para_tipo,
    validar_umbral,
)
from prismapme.errores import DatosInvalidos


def test_catalogos_de_alerta() -> None:
    assert TIPOS_ALERTA == (
        "BRECHA_ACADEMICA",
        "BRECHA_DIA",
        "HABILIDAD",
        "CONVIVENCIA",
    )
    assert DESTINATARIOS_ALERTA == ("DIRECTOR", "UTP", "DOCENTE", "PSICOSOCIAL")
    assert set(TipoAlerta) == {
        TipoAlerta.BRECHA_ACADEMICA,
        TipoAlerta.BRECHA_DIA,
        TipoAlerta.HABILIDAD,
        TipoAlerta.CONVIVENCIA,
    }
    assert set(DestinatarioAlerta) == {
        DestinatarioAlerta.DIRECTOR,
        DestinatarioAlerta.UTP,
        DestinatarioAlerta.DOCENTE,
        DestinatarioAlerta.PSICOSOCIAL,
    }


def test_normalizar_nombre_y_descripcion() -> None:
    assert normalizar_nombre_regla("  Alerta   de notas  ") == "Alerta de notas"
    with pytest.raises(DatosInvalidos, match="al menos 2"):
        normalizar_nombre_regla(" A ")
    with pytest.raises(DatosInvalidos, match="superar 160"):
        normalizar_nombre_regla("x" * 161)

    assert normalizar_descripcion_regla(None) == ""
    assert normalizar_descripcion_regla("  aviso   interno ") == "aviso interno"
    with pytest.raises(DatosInvalidos, match="superar 1000"):
        normalizar_descripcion_regla("x" * 1001)


def test_validar_umbral() -> None:
    assert validar_umbral(0) == 0.0
    assert validar_umbral(100) == 100.0
    assert validar_umbral(85.556) == 85.56
    with pytest.raises(DatosInvalidos, match="finito"):
        validar_umbral(math.nan)
    with pytest.raises(DatosInvalidos, match="finito"):
        validar_umbral(math.inf)
    with pytest.raises(DatosInvalidos, match="entre 0 y 100"):
        validar_umbral(-0.1)
    with pytest.raises(DatosInvalidos, match="entre 0 y 100"):
        validar_umbral(100.1)


def test_evaluar_umbral_con_todos_los_operadores() -> None:
    assert evaluar_umbral(49, 50, OperadorAlerta.MENOR_QUE)
    assert not evaluar_umbral(50, 50, OperadorAlerta.MENOR_QUE)
    assert evaluar_umbral(50, 50, OperadorAlerta.MENOR_O_IGUAL)
    assert evaluar_umbral(51, 50, OperadorAlerta.MAYOR_QUE)
    assert not evaluar_umbral(50, 50, OperadorAlerta.MAYOR_QUE)
    assert evaluar_umbral(50, 50, OperadorAlerta.MAYOR_O_IGUAL)


def test_estados_sugerencias_y_mensajes_de_alerta() -> None:
    assert [estado.value for estado in EstadoAlerta] == [
        "ABIERTA",
        "EN_REVISION",
        "RESUELTA",
        "DESCARTADA",
    ]
    assert formatear_numero(0) == "0"
    assert formatear_numero(50.0) == "50"
    assert formatear_numero(45.556) == "45.56"

    for tipo in TipoAlerta:
        assert sugerencia_para_tipo(tipo)
    mensaje = construir_mensaje_alerta(
        tipo=TipoAlerta.BRECHA_DIA,
        valor=50,
        periodo="INICIAL",
        operador=OperadorAlerta.MENOR_QUE,
        umbral=60,
    )
    assert mensaje == (
        "Brecha en hito DIA: 50 en INICIAL (regla menor que 60)."
    )
