"""Reglas de alerta: tipos, operadores y validaciones (T5.0)."""

from __future__ import annotations

from prismapme.domain.alertas.motor import (
    ETIQUETAS_OPERADOR,
    ETIQUETAS_TIPO,
    SUGERENCIAS,
    EstadoAlerta,
    construir_mensaje_alerta,
    formatear_numero,
    sugerencia_para_tipo,
)
from prismapme.domain.alertas.reglas import (
    DESTINATARIOS_ALERTA,
    TIPOS_ALERTA,
    DestinatarioAlerta,
    OperadorAlerta,
    TipoAlerta,
    evaluar_umbral,
    normalizar_descripcion_regla,
    normalizar_nombre_regla,
    validar_umbral,
)

__all__ = [
    "DESTINATARIOS_ALERTA",
    "DestinatarioAlerta",
    "ETIQUETAS_OPERADOR",
    "ETIQUETAS_TIPO",
    "EstadoAlerta",
    "OperadorAlerta",
    "SUGERENCIAS",
    "TIPOS_ALERTA",
    "TipoAlerta",
    "construir_mensaje_alerta",
    "evaluar_umbral",
    "formatear_numero",
    "normalizar_descripcion_regla",
    "normalizar_nombre_regla",
    "sugerencia_para_tipo",
    "validar_umbral",
]
