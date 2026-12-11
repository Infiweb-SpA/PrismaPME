"""Validación y formato de RUN/RUT chileno (módulo 11).

Sin dependencias: es una regla de dominio pura y se prueba sin base de datos.
"""

from __future__ import annotations


def limpiar_rut(rut: str) -> str:
    """Quita puntos, espacios y guion; deja cuerpo y dígito verificador juntos."""
    return rut.replace(".", "").replace(" ", "").replace("-", "").upper().strip()


def calcular_dv(cuerpo: str) -> str:
    """Dígito verificador de un cuerpo numérico, según el algoritmo del SII."""
    suma = 0
    factor = 2
    for digito in reversed(cuerpo):
        suma += int(digito) * factor
        factor = 2 if factor == 7 else factor + 1

    resto = 11 - (suma % 11)
    if resto == 11:
        return "0"
    if resto == 10:
        return "K"
    return str(resto)


def normalizar_rut(rut: str) -> str:
    """Devuelve ``cuerpo-DV`` sin puntos. Lanza ``ValueError`` si no es plausible."""
    limpio = limpiar_rut(rut)
    if len(limpio) < 2:
        raise ValueError("RUT vacío o incompleto")

    cuerpo, digito = limpio[:-1], limpio[-1]
    if not cuerpo.isdigit():
        raise ValueError("El cuerpo del RUT debe ser numérico")
    if len(cuerpo) < 7 or len(cuerpo) > 8:
        raise ValueError("El cuerpo del RUT debe tener 7 u 8 dígitos")

    return f"{cuerpo}-{digito}"


def validar_rut(rut: str) -> bool:
    """True si el dígito verificador corresponde al cuerpo."""
    try:
        cuerpo, digito = normalizar_rut(rut).split("-")
    except ValueError:
        return False
    return calcular_dv(cuerpo) == digito


def formatear_rut(rut: str) -> str:
    """Devuelve ``12.345.678-9``. Lanza ``ValueError`` si el RUT es inválido."""
    cuerpo, digito = normalizar_rut(rut).split("-")
    con_puntos = f"{int(cuerpo):,}".replace(",", ".")
    return f"{con_puntos}-{digito}"
