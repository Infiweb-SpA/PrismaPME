"""Dominio de talleres y salidas pedagógicas (Fase 3)."""

from __future__ import annotations

from enum import StrEnum


class TipoTaller(StrEnum):
    TALLER = "TALLER"
    SALIDA = "SALIDA"
