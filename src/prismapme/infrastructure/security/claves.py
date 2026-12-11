"""Hash de contraseñas con Argon2id (ADR-004).

La verificación falla de forma controlada: cualquier hash corrupto o clave
incorrecta devuelve ``False`` en vez de propagar una excepción de la librería.
"""

from __future__ import annotations

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError, VerifyMismatchError

_hasher = PasswordHasher()


def hashear(clave: str) -> str:
    return _hasher.hash(clave)


def verificar(hash_guardado: str, clave: str) -> bool:
    try:
        return _hasher.verify(hash_guardado, clave)
    except (VerifyMismatchError, VerificationError, InvalidHashError):
        return False


def necesita_rehash(hash_guardado: str) -> bool:
    try:
        return _hasher.check_needs_rehash(hash_guardado)
    except InvalidHashError:
        return True
