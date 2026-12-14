"""Instrumentos de evaluación: checklists y rúbricas versionadas (T3.2)."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from enum import StrEnum

from prismapme.errores import Conflicto, DatosInvalidos


class TipoInstrumento(StrEnum):
    CHECKLIST = "CHECKLIST"
    RUBRICA = "RUBRICA"


class EstadoVersion(StrEnum):
    BORRADOR = "BORRADOR"
    EN_REVISION = "EN_REVISION"
    OBSERVADO = "OBSERVADO"
    VALIDADO = "VALIDADO"


# Solo estas transiciones son válidas. Una versión observada no se reutiliza:
# quien corrige crea una nueva versión en BORRADOR.
TRANSICIONES: dict[EstadoVersion, frozenset[EstadoVersion]] = {
    EstadoVersion.BORRADOR: frozenset({EstadoVersion.EN_REVISION}),
    EstadoVersion.EN_REVISION: frozenset(
        {EstadoVersion.OBSERVADO, EstadoVersion.VALIDADO}
    ),
    EstadoVersion.OBSERVADO: frozenset(),
    EstadoVersion.VALIDADO: frozenset(),
}


def exigir_transicion(desde: EstadoVersion, hacia: EstadoVersion) -> None:
    if hacia not in TRANSICIONES[desde]:
        raise Conflicto(
            f"No se puede pasar de {desde.value} a {hacia.value}."
        )


@dataclass(frozen=True)
class NivelDefinicion:
    nombre: str
    descripcion: str
    puntaje: int


@dataclass(frozen=True)
class CriterioDefinicion:
    nombre: str
    descripcion: str
    puntaje_maximo: int
    niveles: tuple[NivelDefinicion, ...]


def _texto(valor: str, *, campo: str, minimo: int, maximo: int) -> str:
    limpio = " ".join((valor or "").split())
    if len(limpio) < minimo:
        raise DatosInvalidos(
            f"El campo '{campo}' debe tener al menos {minimo} caracteres."
        )
    if len(limpio) > maximo:
        raise DatosInvalidos(
            f"El campo '{campo}' no puede superar {maximo} caracteres."
        )
    return limpio


def _texto_opcional(valor: str | None, *, campo: str, maximo: int = 1000) -> str:
    limpio = " ".join((valor or "").split())
    if len(limpio) > maximo:
        raise DatosInvalidos(
            f"El campo '{campo}' no puede superar {maximo} caracteres."
        )
    return limpio


def normalizar_definicion(
    tipo: TipoInstrumento, criterios: Sequence[CriterioDefinicion]
) -> list[CriterioDefinicion]:
    """Valida y normaliza los criterios y niveles de una versión."""
    if not criterios:
        raise DatosInvalidos("El instrumento debe tener al menos un criterio.")
    if len(criterios) > 50:
        raise DatosInvalidos("El instrumento no puede superar 50 criterios.")

    normalizados: list[CriterioDefinicion] = []
    nombres_criterio: set[str] = set()

    for criterio in criterios:
        nombre = _texto(criterio.nombre, campo="criterio", minimo=2, maximo=200)
        clave = nombre.casefold()
        if clave in nombres_criterio:
            raise DatosInvalidos(f"Criterio repetido: '{nombre}'.")
        nombres_criterio.add(clave)

        if criterio.puntaje_maximo < 1 or criterio.puntaje_maximo > 10000:
            raise DatosInvalidos(
                "El puntaje máximo de un criterio debe estar entre 1 y 10000."
            )

        if tipo is TipoInstrumento.RUBRICA and len(criterio.niveles) < 2:
            raise DatosInvalidos(
                f"El criterio '{nombre}' de una rúbrica debe tener al menos 2 niveles."
            )

        niveles: list[NivelDefinicion] = []
        nombres_nivel: set[str] = set()
        for nivel in criterio.niveles:
            nombre_nivel = _texto(
                nivel.nombre, campo="nivel", minimo=2, maximo=80
            )
            clave_nivel = nombre_nivel.casefold()
            if clave_nivel in nombres_nivel:
                raise DatosInvalidos(
                    f"Nivel repetido en el criterio '{nombre}': '{nombre_nivel}'."
                )
            nombres_nivel.add(clave_nivel)
            if nivel.puntaje < 0 or nivel.puntaje > criterio.puntaje_maximo:
                raise DatosInvalidos(
                    f"El puntaje del nivel '{nombre_nivel}' debe estar entre 0 y "
                    f"{criterio.puntaje_maximo}."
                )
            niveles.append(
                NivelDefinicion(
                    nombre=nombre_nivel,
                    descripcion=_texto_opcional(nivel.descripcion, campo="descripción"),
                    puntaje=nivel.puntaje,
                )
            )

        normalizados.append(
            CriterioDefinicion(
                nombre=nombre,
                descripcion=_texto_opcional(criterio.descripcion, campo="descripción"),
                puntaje_maximo=criterio.puntaje_maximo,
                niveles=tuple(niveles),
            )
        )

    return normalizados


def validar_nombre_instrumento(nombre: str) -> str:
    return _texto(nombre, campo="nombre", minimo=2, maximo=200)


def validar_descripcion_instrumento(descripcion: str | None) -> str:
    return _texto_opcional(descripcion, campo="descripción")


def normalizar_observaciones(
    observaciones: str | None, *, obligatorias: bool
) -> str | None:
    limpio = " ".join((observaciones or "").split())
    if not limpio:
        if obligatorias:
            raise DatosInvalidos("Indica las observaciones de la revisión.")
        return None
    if len(limpio) < 2:
        raise DatosInvalidos("Las observaciones deben tener al menos 2 caracteres.")
    if len(limpio) > 2000:
        raise DatosInvalidos("Las observaciones no pueden superar 2000 caracteres.")
    return limpio
