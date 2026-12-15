"""Pruebas de las funciones puras de comparativas (dominio, T4.3)."""

from __future__ import annotations

from prismapme.domain.academico.comparativas import (
    Tendencia,
    calcular_tramos,
    calcular_variacion,
    clasificar_tendencia,
    distribucion_logros,
    resumir,
)
from prismapme.domain.academico.dia import HitoDia


def test_resumir_valores() -> None:
    vacio = resumir([])
    assert vacio.cantidad == 0
    assert vacio.promedio is None
    assert vacio.minimo is None
    assert vacio.maximo is None

    solo_nulos = resumir([None, None])
    assert solo_nulos.cantidad == 0

    resumen = resumir([10, 20.555, None, 15])
    assert resumen.cantidad == 3
    assert resumen.promedio == 15.19
    assert resumen.minimo == 10.0
    assert resumen.maximo == 20.55


def test_distribucion_logros_por_tramos() -> None:
    distribucion = distribucion_logros([None, 0, 49.99, 50, 69.99, 70, 100])
    assert distribucion.bajo == 2
    assert distribucion.medio == 2
    assert distribucion.alto == 2
    assert distribucion.total == 6

    vacia = distribucion_logros([])
    assert (vacia.bajo, vacia.medio, vacia.alto, vacia.total) == (0, 0, 0, 0)


def test_variaciones_y_tendencias() -> None:
    assert calcular_variacion(None, 80) is None
    assert calcular_variacion(80, None) is None
    assert calcular_variacion(60, 75.556) == 15.56
    assert calcular_variacion(70, 65) == -5.0

    assert clasificar_tendencia(None) is Tendencia.SIN_DATOS
    assert clasificar_tendencia(0) is Tendencia.ESTABLE
    assert clasificar_tendencia(0.5) is Tendencia.MEJORA
    assert clasificar_tendencia(-0.5) is Tendencia.DESCENSO


def test_calcular_tramos_consecutivos() -> None:
    tramos = calcular_tramos(
        {
            HitoDia.INICIAL: 50,
            HitoDia.INTERMEDIO: 60,
            HitoDia.FINAL: 55,
        }
    )
    assert [(t.desde.value, t.hasta.value) for t in tramos] == [
        ("INICIAL", "INTERMEDIO"),
        ("INTERMEDIO", "FINAL"),
    ]
    assert [t.variacion for t in tramos] == [10.0, -5.0]
    assert [t.tendencia for t in tramos] == [Tendencia.MEJORA, Tendencia.DESCENSO]

    incompletos = calcular_tramos({HitoDia.INICIAL: 70, HitoDia.FINAL: 80})
    assert [t.variacion for t in incompletos] == [None, None]
    assert all(t.tendencia is Tendencia.SIN_DATOS for t in incompletos)
