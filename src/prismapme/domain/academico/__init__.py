"""Reglas de la nómina académica (Fase 2)."""

from __future__ import annotations

from prismapme.errores import DatosInvalidos

LARGO_MINIMO_CURSO = 2
LARGO_MAXIMO_CURSO = 80
LARGO_MAXIMO_NIVEL = 40
LARGO_MINIMO_NOMBRE = 2
LARGO_MAXIMO_NOMBRE = 120


def normalizar_nombre_curso(nombre: str) -> str:
    limpio = " ".join(nombre.split())
    if len(limpio) < LARGO_MINIMO_CURSO:
        raise DatosInvalidos(
            f"El nombre del curso debe tener al menos {LARGO_MINIMO_CURSO} caracteres."
        )
    if len(limpio) > LARGO_MAXIMO_CURSO:
        raise DatosInvalidos(
            f"El nombre del curso no puede superar {LARGO_MAXIMO_CURSO} caracteres."
        )
    return limpio


def normalizar_nivel(nivel: str | None) -> str:
    limpio = " ".join((nivel or "").split())
    if len(limpio) > LARGO_MAXIMO_NIVEL:
        raise DatosInvalidos(
            f"El nivel no puede superar {LARGO_MAXIMO_NIVEL} caracteres."
        )
    return limpio


def normalizar_nombre_persona(valor: str, *, campo: str) -> str:
    """Normaliza nombres o apellidos de un estudiante o apoderado."""
    limpio = " ".join(valor.split())
    if len(limpio) < LARGO_MINIMO_NOMBRE:
        raise DatosInvalidos(
            f"El campo '{campo}' debe tener al menos {LARGO_MINIMO_NOMBRE} caracteres."
        )
    if len(limpio) > LARGO_MAXIMO_NOMBRE:
        raise DatosInvalidos(
            f"El campo '{campo}' no puede superar {LARGO_MAXIMO_NOMBRE} caracteres."
        )
    return limpio
