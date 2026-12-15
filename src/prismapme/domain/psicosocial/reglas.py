"""Reglas de derivación psicosocial (T5.2)."""

from __future__ import annotations

from enum import StrEnum

from prismapme.errores import Conflicto, DatosInvalidos


class EstadoDerivacion(StrEnum):
    PENDIENTE = "PENDIENTE"
    EN_SEGUIMIENTO = "EN_SEGUIMIENTO"
    CERRADA = "CERRADA"


TRANSICIONES_DERIVACION: dict[EstadoDerivacion, frozenset[EstadoDerivacion]] = {
    EstadoDerivacion.PENDIENTE: frozenset(
        {EstadoDerivacion.EN_SEGUIMIENTO, EstadoDerivacion.CERRADA}
    ),
    EstadoDerivacion.EN_SEGUIMIENTO: frozenset({EstadoDerivacion.CERRADA}),
    EstadoDerivacion.CERRADA: frozenset(),
}

LARGO_MAXIMO_MOTIVO = 1000
LARGO_MAXIMO_TEXTO_FICHA = 8000
LARGO_MAXIMO_SEGUIMIENTO = 4000


def puede_transicionar(desde: EstadoDerivacion, hacia: EstadoDerivacion) -> bool:
    return hacia in TRANSICIONES_DERIVACION[desde]


def exigir_transicion(desde: EstadoDerivacion, hacia: EstadoDerivacion) -> None:
    if not puede_transicionar(desde, hacia):
        raise Conflicto(
            f"No se puede pasar la derivación de {desde.value} a {hacia.value}."
        )


def normalizar_texto_clinico(
    valor: str | None,
    *,
    campo: str,
    maximo: int,
    obligatorio: bool = False,
) -> str:
    """Limpia espacios por línea sin perder los saltos de línea."""
    texto = (valor or "").replace("\r\n", "\n").replace("\r", "\n")
    lineas = [" ".join(linea.split()) for linea in texto.split("\n")]
    limpio = "\n".join(lineas).strip()
    if obligatorio and not limpio:
        raise DatosInvalidos(f"El campo '{campo}' no puede estar vacío.")
    if len(limpio) > maximo:
        raise DatosInvalidos(
            f"El campo '{campo}' no puede superar {maximo} caracteres."
        )
    return limpio
