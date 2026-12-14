"""Errores de negocio con traducción HTTP conocida.

Viven en un módulo compartido para que dominio, aplicación e interfaces hablen
el mismo idioma sin acoplarse. La capa HTTP los convierte a Problem Details en
`interfaces/api/problems.py`.
"""

from __future__ import annotations


class ErrorPrisma(Exception):
    """Base de los errores esperados. Todos terminan en una respuesta controlada."""

    estado_http: int = 400
    titulo: str = "Error"

    def __init__(self, detalle: str) -> None:
        super().__init__(detalle)
        self.detalle = detalle


class DatosInvalidos(ErrorPrisma):
    """El dato no cumple una regla de negocio o de formato."""

    estado_http = 422
    titulo = "Solicitud inválida"


class NoEncontrado(ErrorPrisma):
    """El recurso no existe o está fuera del alcance del usuario."""

    estado_http = 404
    titulo = "No encontrado"


class Conflicto(ErrorPrisma):
    """La operación choca con el estado actual (duplicado, transición inválida)."""

    estado_http = 409
    titulo = "Conflicto"


class NoAutenticado(ErrorPrisma):
    """Falta la credencial, es inválida o expiró."""

    estado_http = 401
    titulo = "No autenticado"


class Prohibido(ErrorPrisma):
    """El usuario está autenticado pero no tiene el permiso requerido."""

    estado_http = 403
    titulo = "Acceso denegado"


class DemasiadosIntentos(ErrorPrisma):
    """La cuenta está bloqueada temporalmente por intentos fallidos."""

    estado_http = 429
    titulo = "Demasiados intentos"
