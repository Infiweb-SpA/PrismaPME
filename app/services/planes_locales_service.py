import re
from datetime import date

from app.core.config import get_settings

_HORA_RE = re.compile(r"^([01]\d|2[0-3]):([0-5]\d)$")


def validar_dia_reunion(fecha: date, *, solo_miercoles: bool | None = None) -> None:
    """Valida que la reunion se agende en miercoles segun configuracion del establecimiento."""
    if solo_miercoles is None:
        solo_miercoles = get_settings().reuniones_solo_miercoles
    if solo_miercoles and fecha.weekday() != 2:
        raise ValueError("Las reuniones de plan local deben agendarse en día miércoles.")


def parse_hora(valor: str | None) -> str | None:
    texto = (valor or "").strip()
    if not texto:
        return None
    if not _HORA_RE.match(texto):
        raise ValueError("Hora inválida (use formato HH:MM).")
    return texto


def validar_rango_horas(hora_inicio: str | None, hora_termino: str | None) -> None:
    if hora_inicio and hora_termino and hora_termino < hora_inicio:
        raise ValueError("La hora de término no puede ser anterior a la hora de inicio.")
