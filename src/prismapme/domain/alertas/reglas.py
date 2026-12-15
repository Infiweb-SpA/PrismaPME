"""Dominio de reglas de alerta (T5.0).

Una regla combina un tipo de alerta, un operador y un umbral (escala 0..100),
un destinatario por rol y una activación anual. El motor de T5.1 evaluará
estas reglas contra los datos del año escolar.
"""

from __future__ import annotations

from enum import StrEnum
from math import isfinite

from prismapme.errores import DatosInvalidos


class TipoAlerta(StrEnum):
    BRECHA_ACADEMICA = "BRECHA_ACADEMICA"
    BRECHA_DIA = "BRECHA_DIA"
    HABILIDAD = "HABILIDAD"
    CONVIVENCIA = "CONVIVENCIA"


class OperadorAlerta(StrEnum):
    MENOR_QUE = "MENOR_QUE"
    MENOR_O_IGUAL = "MENOR_O_IGUAL"
    MAYOR_QUE = "MAYOR_QUE"
    MAYOR_O_IGUAL = "MAYOR_O_IGUAL"


class DestinatarioAlerta(StrEnum):
    DIRECTOR = "DIRECTOR"
    UTP = "UTP"
    DOCENTE = "DOCENTE"
    PSICOSOCIAL = "PSICOSOCIAL"


TIPOS_ALERTA: tuple[str, ...] = tuple(item.value for item in TipoAlerta)
DESTINATARIOS_ALERTA: tuple[str, ...] = tuple(
    item.value for item in DestinatarioAlerta
)

LARGO_MINIMO_NOMBRE = 2
LARGO_MAXIMO_NOMBRE = 160
LARGO_MAXIMO_DESCRIPCION = 1000
UMBRAL_MINIMO = 0.0
UMBRAL_MAXIMO = 100.0


def normalizar_nombre_regla(nombre: str) -> str:
    limpio = " ".join((nombre or "").split())
    if len(limpio) < LARGO_MINIMO_NOMBRE:
        raise DatosInvalidos(
            f"El nombre de la regla debe tener al menos {LARGO_MINIMO_NOMBRE} caracteres."
        )
    if len(limpio) > LARGO_MAXIMO_NOMBRE:
        raise DatosInvalidos(
            "El nombre de la regla no puede superar "
            f"{LARGO_MAXIMO_NOMBRE} caracteres."
        )
    return limpio


def normalizar_descripcion_regla(descripcion: str | None) -> str:
    limpio = " ".join((descripcion or "").split())
    if len(limpio) > LARGO_MAXIMO_DESCRIPCION:
        raise DatosInvalidos(
            "La descripción no puede superar "
            f"{LARGO_MAXIMO_DESCRIPCION} caracteres."
        )
    return limpio


def validar_umbral(umbral: float) -> float:
    if not isfinite(umbral):
        raise DatosInvalidos("El umbral debe ser un número finito.")
    if umbral < UMBRAL_MINIMO or umbral > UMBRAL_MAXIMO:
        raise DatosInvalidos(
            f"El umbral debe estar entre {UMBRAL_MINIMO:g} y {UMBRAL_MAXIMO:g}."
        )
    return round(float(umbral), 2)


def evaluar_umbral(
    valor: float, umbral: float, operador: OperadorAlerta
) -> bool:
    """Compara un valor con el umbral según el operador de la regla."""
    if operador is OperadorAlerta.MENOR_QUE:
        return valor < umbral
    if operador is OperadorAlerta.MENOR_O_IGUAL:
        return valor <= umbral
    if operador is OperadorAlerta.MAYOR_QUE:
        return valor > umbral
    return valor >= umbral
