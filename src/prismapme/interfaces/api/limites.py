"""Límite de solicitudes para los endpoints públicos.

Es un limitador en memoria por proceso. Con una sola instancia (el caso
on-premise y el despliegue simple en nube) alcanza; si algún día hay varias
instancias, habrá que moverlo a un almacén compartido.
"""

from __future__ import annotations

import threading
import time
from collections import deque

from fastapi import Request

from prismapme.errores import DemasiadosIntentos
from prismapme.interfaces.api.dependencias import PoliticaDep


class Limitador:
    """Ventana deslizante simple por clave."""

    def __init__(self, maximo: int = 30, ventana_segundos: int = 60) -> None:
        self._maximo = maximo
        self._ventana = ventana_segundos
        self._eventos: dict[str, deque[float]] = {}
        self._candado = threading.Lock()

    def permitir(self, clave: str, ahora: float | None = None) -> bool:
        momento = time.monotonic() if ahora is None else ahora
        with self._candado:
            cola = self._eventos.setdefault(clave, deque())
            while cola and momento - cola[0] > self._ventana:
                cola.popleft()
            if len(cola) >= self._maximo:
                return False
            cola.append(momento)
            return True


_limitador_publico = Limitador(maximo=30, ventana_segundos=60)


def limitar_publico(request: Request) -> None:
    """Dependencia de FastAPI: 30 solicitudes por minuto por IP y ruta.

    La ruta incluye el token del enlace (o el identificador de la evidencia), así
    que el límite es por IP y por enlace, no global por IP.
    """
    limitador = getattr(request.app.state, "limitador_publico", _limitador_publico)
    ip = request.client.host if request.client else "desconocida"
    if not limitador.permitir(f"{ip}:{request.url.path}"):
        raise DemasiadosIntentos(
            "Demasiadas solicitudes desde esta conexión. Espera un minuto."
        )


def limitar_login(request: Request, politica: PoliticaDep) -> None:
    """Dependencia de FastAPI: intentos de login por IP y minuto.

    El bloqueo por cuenta no frena una lista de correos distinta por intento;
    este límite sí. El estado vive en la aplicación, no en el módulo, para que
    cada instancia (y cada prueba) tenga su propio contador.
    """
    limitador = getattr(request.app.state, "limitador_login", None)
    if limitador is None:
        limitador = Limitador(
            maximo=politica.intentos_login_por_minuto, ventana_segundos=60
        )
        request.app.state.limitador_login = limitador

    ip = request.client.host if request.client else "desconocida"
    if not limitador.permitir(f"login:{ip}"):
        raise DemasiadosIntentos(
            "Demasiados intentos de inicio de sesión. Espera un minuto."
        )
