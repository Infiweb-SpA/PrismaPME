"""Reglas de la ingesta Appoderado (T4.1)."""

from __future__ import annotations

from collections.abc import Mapping

from prismapme.errores import DatosInvalidos

CAMPOS_DESTINO: tuple[str, ...] = (
    "run",
    "periodo",
    "asignatura",
    "nota",
    "asistencia",
    "anotacion",
)
CAMPOS_CONTENIDO: tuple[str, ...] = ("asignatura", "nota", "asistencia", "anotacion")

NOTA_MINIMA = 1.0
NOTA_MAXIMA = 7.0
LARGO_MAXIMO_ASIGNATURA = 80
LARGO_MAXIMO_PERIODO = 50
LARGO_MAXIMO_ANOTACION = 1000


def validar_mapeo(mapeo: Mapping[str, str]) -> dict[str, str]:
    """Valida el mapeo ``campo_destino -> columna_origen``."""
    limpio: dict[str, str] = {}
    for campo, columna in mapeo.items():
        if campo not in CAMPOS_DESTINO:
            raise DatosInvalidos(
                f"Campo de destino desconocido: '{campo}'. "
                f"Permitidos: {', '.join(CAMPOS_DESTINO)}."
            )
        columna_limpia = " ".join(str(columna or "").split())
        if not columna_limpia:
            raise DatosInvalidos(f"La columna para '{campo}' no puede estar vacía.")
        limpio[campo] = columna_limpia

    if "run" not in limpio:
        raise DatosInvalidos("El mapeo debe indicar la columna del RUN.")
    if not any(campo in limpio for campo in CAMPOS_CONTENIDO):
        raise DatosInvalidos(
            "El mapeo debe incluir al menos una columna de notas, asistencia o anotaciones."
        )
    return limpio


def parsear_decimal(valor: str | None, *, campo: str) -> float | None:
    texto = " ".join((valor or "").split()).replace("%", "").replace(",", ".")
    if not texto:
        return None
    try:
        return float(texto)
    except ValueError as error:
        raise DatosInvalidos(f"El campo '{campo}' no es numérico: '{valor}'.") from error


def validar_nota(valor: str | None) -> float | None:
    nota = parsear_decimal(valor, campo="nota")
    if nota is None:
        return None
    if nota < NOTA_MINIMA or nota > NOTA_MAXIMA:
        raise DatosInvalidos(
            f"La nota debe estar entre {NOTA_MINIMA} y {NOTA_MAXIMA}: '{valor}'."
        )
    return nota


def validar_asistencia(valor: str | None) -> float | None:
    asistencia = parsear_decimal(valor, campo="asistencia")
    if asistencia is None:
        return None
    if asistencia < 0 or asistencia > 100:
        raise DatosInvalidos(
            f"La asistencia debe estar entre 0 y 100: '{valor}'."
        )
    return asistencia


def normalizar_texto(valor: str | None, *, campo: str, maximo: int) -> str:
    limpio = " ".join((valor or "").split())
    if len(limpio) > maximo:
        raise DatosInvalidos(f"El campo '{campo}' no puede superar {maximo} caracteres.")
    return limpio
