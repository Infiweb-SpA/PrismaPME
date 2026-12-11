"""Emisión y lectura de tokens (ADR-004).

- Access token: JWT firmado, corto, sin estado.
- Refresh token: cadena aleatoria opaca. En base se guarda solo su SHA-256, así
  que un volcado de la tabla no permite reutilizar sesiones.
"""

from __future__ import annotations

import hashlib
import secrets
from datetime import UTC, datetime, timedelta
from typing import Any

import jwt as pyjwt

from prismapme.errores import NoAutenticado

TIPO_ACCESS = "access"


def crear_access_token(
    usuario_id: str,
    *,
    secreto: str,
    minutos: int,
    algoritmo: str = "HS256",
    ahora: datetime | None = None,
) -> tuple[str, datetime]:
    momento = ahora or datetime.now(UTC)
    expira = momento + timedelta(minutes=minutos)
    carga: dict[str, Any] = {
        "sub": usuario_id,
        "iat": int(momento.timestamp()),
        "exp": int(expira.timestamp()),
        "type": TIPO_ACCESS,
        "jti": secrets.token_hex(8),
    }
    return pyjwt.encode(carga, secreto, algorithm=algoritmo), expira


def leer_access_token(token: str, *, secreto: str, algoritmo: str = "HS256") -> str:
    """Devuelve el id del usuario. Lanza `NoAutenticado` si el token no sirve."""
    try:
        carga = pyjwt.decode(
            token,
            secreto,
            algorithms=[algoritmo],
            options={"require": ["exp", "sub"]},
        )
    except pyjwt.ExpiredSignatureError as error:
        raise NoAutenticado("La sesión expiró. Vuelve a iniciar sesión.") from error
    except pyjwt.InvalidTokenError as error:
        raise NoAutenticado("El token de acceso no es válido.") from error

    if carga.get("type") != TIPO_ACCESS:
        raise NoAutenticado("El token no es de acceso.")

    return str(carga["sub"])


def generar_refresh_token() -> str:
    return secrets.token_urlsafe(48)


def hash_refresh_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()
