"""Hash de contraseñas con Argon2id (ADR-004).

La verificación falla de forma controlada: cualquier hash corrupto o clave
incorrecta devuelve ``False`` en vez de propagar una excepción de la librería.
"""

from __future__ import annotations

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError, VerifyMismatchError

_hasher = PasswordHasher()

# Hash ficticio de una clave aleatoria: se verifica cuando el usuario no existe,
# para que el tiempo de respuesta no revele si el correo está registrado.
_HASH_FICTICIO = _hasher.hash("clave-ficticia-para-igualar-tiempos")


def hashear(clave: str) -> str:
    return _hasher.hash(clave)


def verificar(hash_guardado: str, clave: str) -> bool:
    try:
        return _hasher.verify(hash_guardado, clave)
    except (VerifyMismatchError, VerificationError, InvalidHashError):
        return False


def verificar_ficticio(clave: str) -> None:
    """Gasta el mismo trabajo que una verificación real y descarta el resultado."""
    verificar(_HASH_FICTICIO, clave)


def necesita_rehash(hash_guardado: str) -> bool:
    try:
        return _hasher.check_needs_rehash(hash_guardado)
    except InvalidHashError:
        return True
