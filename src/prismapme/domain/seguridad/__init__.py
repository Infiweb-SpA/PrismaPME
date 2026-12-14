"""Seguridad del dominio de identidad: credenciales y catálogo de permisos."""

from prismapme.domain.seguridad.catalogo import (
    DESCRIPCIONES_ROL,
    MATRIZ_PERMISOS,
    PERMISOS,
    RolSistema,
)
from prismapme.domain.seguridad.politica import (
    LARGO_MINIMO_CLAVE,
    normalizar_correo,
    validar_clave,
    validar_correo,
)

__all__ = [
    "DESCRIPCIONES_ROL",
    "LARGO_MINIMO_CLAVE",
    "MATRIZ_PERMISOS",
    "PERMISOS",
    "RolSistema",
    "normalizar_correo",
    "validar_clave",
    "validar_correo",
]
