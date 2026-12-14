"""Tipo de actividad de un acceso público."""

from __future__ import annotations

from enum import StrEnum


class TipoAcceso(StrEnum):
    SALIDA = "SALIDA"
    REUNION = "REUNION"
    ENTREVISTA = "ENTREVISTA"
