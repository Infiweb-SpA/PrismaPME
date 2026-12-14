"""Reglas de las acciones PME (T2.3)."""

from __future__ import annotations

from datetime import date

from prismapme.errores import DatosInvalidos


def normalizar_texto(
    valor: str, *, campo: str, minimo: int = 2, maximo: int = 200
) -> str:
    limpio = " ".join(valor.split())
    if len(limpio) < minimo:
        raise DatosInvalidos(
            f"El campo '{campo}' debe tener al menos {minimo} caracteres."
        )
    if len(limpio) > maximo:
        raise DatosInvalidos(
            f"El campo '{campo}' no puede superar {maximo} caracteres."
        )
    return limpio


def validar_fechas(inicio: date | None, fin: date | None) -> None:
    if inicio is not None and fin is not None and fin < inicio:
        raise DatosInvalidos("La fecha de término no puede ser anterior a la de inicio.")


def validar_presupuesto(monto: int) -> int:
    if monto < 0:
        raise DatosInvalidos("El presupuesto no puede ser negativo.")
    return monto
