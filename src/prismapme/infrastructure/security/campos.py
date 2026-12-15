"""Cifrado en reposo de campos clínicos psicosociales (ADR-008, T5.2)."""

from __future__ import annotations

import base64
import hashlib

from cryptography.fernet import Fernet, InvalidToken

from prismapme.config import get_settings

PREFIJO_CIFRADO = "enc:v1:"


def _clave() -> bytes:
    ajustes = get_settings()
    secreto = ajustes.psicosocial_clave or ajustes.jwt_secreto
    resumen = hashlib.sha256(
        f"prismapme:psicosocial:{secreto}".encode()
    ).digest()
    return base64.urlsafe_b64encode(resumen)


def cifrar_campo(texto: str) -> str:
    if not texto:
        return texto
    token = Fernet(_clave()).encrypt(texto.encode("utf-8")).decode("ascii")
    return f"{PREFIJO_CIFRADO}{token}"


def descifrar_campo(texto: str) -> str:
    if not texto or not texto.startswith(PREFIJO_CIFRADO):
        return texto
    token = texto[len(PREFIJO_CIFRADO) :].encode("ascii")
    try:
        return Fernet(_clave()).decrypt(token).decode("utf-8")
    except InvalidToken as error:
        raise RuntimeError(
            "No se pudo descifrar un campo clínico psicosocial."
        ) from error
