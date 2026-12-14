"""Emisión y lectura de tokens (ADR-004).

- Access token: JWT firmado, corto, sin estado. Lleva ``jti`` para poder
  revocarlo individualmente desde la denylist.
- Refresh token: cadena aleatoria opaca. En base se guarda solo su SHA-256, así
  que un volcado de la tabla no permite reutilizar sesiones.
"""

from __future__ import annotations

import hashlib
import secrets
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any

import jwt as pyjwt

from prismapme.errores import NoAutenticado

TIPO_ACCESS = "access"


@dataclass(frozen=True)
class AccessTokenLeido:
    """Datos del JWT que la API necesita para identificar y revocar la sesión."""

    usuario_id: str
    jti: str
    emitido_en: datetime
    expira_en: datetime
    marca_revocacion: str


def crear_access_token(
    usuario_id: str,
    *,
    secreto: str,
    minutos: int,
    algoritmo: str = "HS256",
    ahora: datetime | None = None,
    marca_revocacion: str = "",
) -> tuple[str, datetime]:
    momento = ahora or datetime.now(UTC)
    expira = momento + timedelta(minutes=minutos)
    carga: dict[str, Any] = {
        "sub": usuario_id,
        "iat": int(momento.timestamp()),
        "exp": int(expira.timestamp()),
        "type": TIPO_ACCESS,
        "jti": secrets.token_hex(8),
        # Marca de la última revocación masiva del usuario. Si cambia, el token
        # queda invalidado aunque su firma y su expiración sigan siendo válidas.
        "rev": marca_revocacion,
    }
    return pyjwt.encode(carga, secreto, algorithm=algoritmo), expira


def leer_access_token(
    token: str, *, secreto: str, algoritmo: str = "HS256"
) -> AccessTokenLeido:
    """Devuelve los datos del token. Lanza `NoAutenticado` si no sirve."""
    try:
        carga = pyjwt.decode(
            token,
            secreto,
            algorithms=[algoritmo],
            options={"require": ["exp", "sub", "iat", "jti"]},
        )
    except pyjwt.ExpiredSignatureError as error:
        raise NoAutenticado("La sesión expiró. Vuelve a iniciar sesión.") from error
    except pyjwt.InvalidTokenError as error:
        raise NoAutenticado("El token de acceso no es válido.") from error

    if carga.get("type") != TIPO_ACCESS:
        raise NoAutenticado("El token no es de acceso.")

    return AccessTokenLeido(
        usuario_id=str(carga["sub"]),
        jti=str(carga["jti"]),
        emitido_en=datetime.fromtimestamp(int(carga["iat"]), UTC),
        expira_en=datetime.fromtimestamp(int(carga["exp"]), UTC),
        marca_revocacion=str(carga.get("rev") or ""),
    )


def generar_refresh_token() -> str:
    return secrets.token_urlsafe(48)


def hash_refresh_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()
