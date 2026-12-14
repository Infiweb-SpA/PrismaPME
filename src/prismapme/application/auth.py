"""Casos de uso de sesión: alta de usuario, login, refresco y logout (ADR-004).

Dos detalles que importan:

1. El contador de intentos fallidos se **confirma** antes de lanzar el error.
   Si no, el rollback del `UnitOfWork` borraría el intento y el bloqueo nunca
   se activaría.
2. Un refresh token ya rotado que vuelve a presentarse se trata como reuso:
   se revocan todas las sesiones del usuario.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from sqlalchemy.orm import Session

from prismapme.domain.seguridad.politica import (
    normalizar_correo,
    validar_clave,
    validar_correo,
)
from prismapme.errores import Conflicto, DatosInvalidos, DemasiadosIntentos, NoAutenticado
from prismapme.infrastructure.db.models import RefreshToken, Usuario
from prismapme.infrastructure.db.repository import RepositorioBase
from prismapme.infrastructure.db.unit_of_work import UnitOfWork
from prismapme.infrastructure.security.claves import hashear, verificar, verificar_ficticio
from prismapme.infrastructure.security.tokens import (
    crear_access_token,
    generar_refresh_token,
    hash_refresh_token,
)

LARGO_MINIMO_NOMBRE = 2


@dataclass(frozen=True)
class PoliticaSesion:
    secreto: str
    algoritmo: str = "HS256"
    minutos_access: int = 15
    dias_refresh: int = 7
    intentos_maximos: int = 5
    minutos_bloqueo: int = 15


@dataclass(frozen=True)
class ParDeTokens:
    access_token: str
    refresh_token: str
    expira_en: datetime
    usuario: Usuario


# --- usuarios --------------------------------------------------------------


def usuario_por_id(uow: UnitOfWork, usuario_id: str) -> Usuario | None:
    return uow.requiere_sesion().get(Usuario, usuario_id)


def usuario_por_correo(sesion: Session, correo: str) -> Usuario | None:
    encontrados = RepositorioBase(Usuario, sesion).filtrar(correo=normalizar_correo(correo))
    return encontrados[0] if encontrados else None


def crear_usuario(
    uow: UnitOfWork,
    *,
    nombre: str,
    correo: str,
    clave: str,
    activo: bool = True,
) -> Usuario:
    correo_normalizado = validar_correo(correo)
    validar_clave(clave)

    nombre_limpio = " ".join(nombre.split())
    if len(nombre_limpio) < LARGO_MINIMO_NOMBRE:
        raise DatosInvalidos("El nombre debe tener al menos 2 caracteres.")

    repositorio = RepositorioBase(Usuario, uow.requiere_sesion())
    if repositorio.filtrar(correo=correo_normalizado):
        raise Conflicto("Ya existe un usuario con ese correo.")

    return repositorio.agregar(
        Usuario(
            nombre=nombre_limpio,
            correo=correo_normalizado,
            hash_clave=hashear(clave),
            activo=activo,
        )
    )


# --- sesión ----------------------------------------------------------------


def _emitir(
    uow: UnitOfWork, usuario: Usuario, politica: PoliticaSesion, momento: datetime
) -> ParDeTokens:
    sesion = uow.requiere_sesion()

    access, expira = crear_access_token(
        usuario.id,
        secreto=politica.secreto,
        minutos=politica.minutos_access,
        algoritmo=politica.algoritmo,
        ahora=momento,
    )
    refresco = generar_refresh_token()

    sesion.add(
        RefreshToken(
            usuario_id=usuario.id,
            hash_token=hash_refresh_token(refresco),
            expira_en=momento + timedelta(days=politica.dias_refresh),
        )
    )
    sesion.flush()

    return ParDeTokens(
        access_token=access,
        refresh_token=refresco,
        expira_en=expira,
        usuario=usuario,
    )


def autenticar(
    uow: UnitOfWork,
    *,
    correo: str,
    clave: str,
    politica: PoliticaSesion,
    ahora: datetime | None = None,
) -> ParDeTokens:
    momento = ahora or datetime.now(UTC)
    sesion = uow.requiere_sesion()
    usuario = usuario_por_correo(sesion, correo)

    if (
        usuario is not None
        and usuario.bloqueado_hasta is not None
        and usuario.bloqueado_hasta > momento
    ):
        restante = max(
            1, int((usuario.bloqueado_hasta - momento).total_seconds() // 60) + 1
        )
        raise DemasiadosIntentos(
            f"Demasiados intentos fallidos. Intenta de nuevo en {restante} minuto(s)."
        )

    if usuario is None or not usuario.activo:
        # Mismo mensaje que una clave incorrecta y mismo costo de verificación:
        # no se revela ni por texto ni por tiempo si el correo existe.
        verificar_ficticio(clave)
        raise NoAutenticado("Correo o clave incorrectos.")

    if not verificar(usuario.hash_clave, clave):
        usuario.intentos_fallidos += 1
        if usuario.intentos_fallidos >= politica.intentos_maximos:
            usuario.bloqueado_hasta = momento + timedelta(minutes=politica.minutos_bloqueo)
            usuario.intentos_fallidos = 0
        sesion.flush()
        uow.confirmar()
        raise NoAutenticado("Correo o clave incorrectos.")

    usuario.intentos_fallidos = 0
    usuario.bloqueado_hasta = None
    return _emitir(uow, usuario, politica, momento)


def _por_hash(sesion: Session, hash_token: str) -> RefreshToken | None:
    encontrados = RepositorioBase(RefreshToken, sesion).filtrar(hash_token=hash_token)
    return encontrados[0] if encontrados else None


def _revocar_todas(sesion: Session, usuario_id: str, momento: datetime) -> None:
    for registro in RepositorioBase(RefreshToken, sesion).filtrar(usuario_id=usuario_id):
        if registro.revocado_en is None:
            registro.revocado_en = momento
    sesion.flush()


def refrescar(
    uow: UnitOfWork,
    *,
    token: str,
    politica: PoliticaSesion,
    ahora: datetime | None = None,
) -> ParDeTokens:
    momento = ahora or datetime.now(UTC)
    sesion = uow.requiere_sesion()

    registro = _por_hash(sesion, hash_refresh_token(token))
    if registro is None:
        raise NoAutenticado("La sesión no es válida. Inicia sesión nuevamente.")

    if registro.revocado_en is not None:
        # Reuso de un token ya rotado: se cierran todas las sesiones del usuario.
        _revocar_todas(sesion, registro.usuario_id, momento)
        uow.confirmar()
        raise NoAutenticado("La sesión fue revocada. Inicia sesión nuevamente.")

    if registro.expira_en <= momento:
        registro.revocado_en = momento
        sesion.flush()
        uow.confirmar()
        raise NoAutenticado("La sesión expiró. Inicia sesión nuevamente.")

    usuario = sesion.get(Usuario, registro.usuario_id)
    if usuario is None or not usuario.activo:
        raise NoAutenticado("La sesión no es válida.")

    nuevo = _emitir(uow, usuario, politica, momento)

    creado = _por_hash(sesion, hash_refresh_token(nuevo.refresh_token))
    registro.revocado_en = momento
    if creado is not None:
        registro.reemplazado_por_id = creado.id
    sesion.flush()

    return nuevo


def cerrar_sesion(
    uow: UnitOfWork, *, token: str, ahora: datetime | None = None
) -> str | None:
    """Revoca el refresh y devuelve el usuario dueño, si se encontró."""
    momento = ahora or datetime.now(UTC)
    registro = _por_hash(uow.requiere_sesion(), hash_refresh_token(token))
    if registro is None:
        return None
    if registro.revocado_en is None:
        registro.revocado_en = momento
        uow.requiere_sesion().flush()
    return registro.usuario_id
