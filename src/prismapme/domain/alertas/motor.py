"""Estados y mensajes de las alertas generadas (T5.1)."""

from __future__ import annotations

from enum import StrEnum

from prismapme.domain.alertas.reglas import OperadorAlerta, TipoAlerta


class EstadoAlerta(StrEnum):
    ABIERTA = "ABIERTA"
    EN_REVISION = "EN_REVISION"
    RESUELTA = "RESUELTA"
    DESCARTADA = "DESCARTADA"


ETIQUETAS_TIPO: dict[TipoAlerta, str] = {
    TipoAlerta.BRECHA_ACADEMICA: "Brecha académica",
    TipoAlerta.BRECHA_DIA: "Brecha en hito DIA",
    TipoAlerta.HABILIDAD: "Logro en talleres",
    TipoAlerta.CONVIVENCIA: "Convivencia formativa",
}

ETIQUETAS_OPERADOR: dict[OperadorAlerta, str] = {
    OperadorAlerta.MENOR_QUE: "menor que",
    OperadorAlerta.MENOR_O_IGUAL: "menor o igual que",
    OperadorAlerta.MAYOR_QUE: "mayor que",
    OperadorAlerta.MAYOR_O_IGUAL: "mayor o igual que",
}

# Orientaciones genéricas de apoyo. El Manual de Buenas Prácticas Docentes
# aún no tiene fuente cargada en el repositorio; cuando exista, estas
# sugerencias se reemplazarán por las estrategias oficiales del Manual.
SUGERENCIAS: dict[TipoAlerta, str] = {
    TipoAlerta.BRECHA_ACADEMICA: (
        "Revisar la evolución por período y acordar refuerzo focalizado con el "
        "equipo docente."
    ),
    TipoAlerta.BRECHA_DIA: (
        "Revisar el hito con la UTP y priorizar talleres de refuerzo en el "
        "indicador más descendido."
    ),
    TipoAlerta.HABILIDAD: (
        "Retroalimentar los criterios del instrumento y programar una nueva "
        "evaluación de práctica."
    ),
    TipoAlerta.CONVIVENCIA: (
        "Coordinar una medida formativa y reparadora con el equipo de convivencia."
    ),
}


def formatear_numero(valor: float) -> str:
    texto = f"{float(valor):.2f}".rstrip("0").rstrip(".")
    return texto or "0"


def sugerencia_para_tipo(tipo: TipoAlerta) -> str | None:
    return SUGERENCIAS.get(tipo)


def construir_mensaje_alerta(
    *,
    tipo: TipoAlerta,
    valor: float,
    periodo: str,
    operador: OperadorAlerta,
    umbral: float,
) -> str:
    etiqueta = ETIQUETAS_TIPO.get(tipo, str(tipo))
    comparacion = ETIQUETAS_OPERADOR.get(operador, str(operador))
    return (
        f"{etiqueta}: {formatear_numero(valor)} en {periodo} "
        f"(regla {comparacion} {formatear_numero(umbral)})."
    )
