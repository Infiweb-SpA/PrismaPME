import time

from fastapi import Request

from app.core.config import get_settings


def _now() -> int:
    return int(time.time())


def start_session_activity(request: Request) -> None:
    """Registra el inicio de una sesion autenticada (marca de ultima actividad)."""
    request.session["last_activity"] = _now()


def enforce_idle_timeout(request: Request) -> bool:
    """Devuelve True si la sesion del usuario caduco por inactividad y la limpia.

    Si la sesion sigue vigente, actualiza la marca de ultima actividad (timeout deslizante).
    """
    if not request.session.get("user_id"):
        return False
    settings = get_settings()
    timeout_seconds = settings.session_idle_timeout_minutes * 60
    raw = request.session.get("last_activity")
    now = _now()
    if raw is None:
        # Sesiones creadas antes de habilitar el control de inactividad: se marcan ahora.
        request.session["last_activity"] = now
        return False
    try:
        last = int(raw)
    except (TypeError, ValueError):
        request.session.clear()
        return True
    if timeout_seconds > 0 and now - last >= timeout_seconds:
        request.session.clear()
        return True
    request.session["last_activity"] = now
    return False
