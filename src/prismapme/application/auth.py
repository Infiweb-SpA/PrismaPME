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

from sqlalchemy import and_, delete, or_, select
from sqlalchemy.orm import Session

from prismapme.domain.seguridad.politica import (
    normalizar_correo,
    validar_clave,
    validar_correo,
)
from prismapme.errores import Conflicto, DatosInvalidos, DemasiadosIntentos, NoAutenticado
from prismapme.infrastructure.db.models import (
    AccessTokenRevocado,
    RefreshToken,
    Usuario,
)
from prismapme.infrastructure.db.repository import RepositorioBase
from prismapme.infrastructure.db.unit_of_work import UnitOfWork
from prismapme.infrastructure.security.claves import (
    hashear,
    verificar,
    verificar_ficticio,
)
from prismapme.infrastructure.security.tokens import (
    crear_access_token,
    generar_refresh_token,
    hash_refresh_token,
    leer_access_token,
)

LARGO_MINIMO_NOMBRE = 2
RETENCION_DIAS_POR_DEFECTO = 30
NOMBRE_COOKIE_POR_DEFECTO = "prismapme_refresh"


@dataclass(frozen=True)
class PoliticaSesion:
    secreto: str
    algoritmo: str = "HS256"
    minutos_access: int = 15
    dias_refresh: int = 7
    intentos_maximos: int = 5
    minutos_bloqueo: int = 15
    intentos_login_por_minuto: int = 20
    nombre_cookie: str = NOMBRE_COOKIE_POR_DEFECTO
    cookie_segura: bool = False


@dataclass(frozen=True)
class ParDeTokens:
    access_token: str
    refresh_token: str
    expira_en: datetime
    usuario: Usuario


@dataclass(frozen=True)
class LimpiezaTokens:
    refresh_eliminados: int
    access_eliminados: int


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

    marca = (
        usuario.sesiones_revocadas_en.isoformat()
        if usuario.sesiones_revocadas_en is not None
        else ""
    )
    access, expira = crear_access_token(
        usuario.id,
        secreto=politica.secreto,
        minutos=politica.minutos_access,
        algoritmo=politica.algoritmo,
        ahora=momento,
        marca_revocacion=marca,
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

    # Los access tokens ya emitidos también mueren: la marca corta por `iat`.
    usuario = sesion.get(Usuario, usuario_id)
    if usuario is not None:
        usuario.sesiones_revocadas_en = momento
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


def revocar_access(
    uow: UnitOfWork,
    *,
    token: str,
    politica: PoliticaSesion,
    ahora: datetime | None = None,
) -> str | None:
    """Agrega el `jti` del access token a la denylist. Ignora tokens inválidos."""
    try:
        datos = leer_access_token(
            token, secreto=politica.secreto, algoritmo=politica.algoritmo
        )
    except NoAutenticado:
        return None

    momento = ahora or datetime.now(UTC)
    sesion = uow.requiere_sesion()
    if datos.expira_en > momento:
        ya_esta = sesion.scalars(
            select(AccessTokenRevocado).where(AccessTokenRevocado.jti == datos.jti)
        ).first()
        if ya_esta is None:
            sesion.add(
                AccessTokenRevocado(
                    jti=datos.jti,
                    usuario_id=datos.usuario_id,
                    expira_en=datos.expira_en,
                )
            )
            sesion.flush()
    return datos.usuario_id


def cerrar_sesion(
    uow: UnitOfWork,
    *,
    token: str | None,
    access_token: str | None = None,
    politica: PoliticaSesion | None = None,
    ahora: datetime | None = None,
) -> str | None:
    """Revoca el refresh y, si se recibe, el access token. Devuelve el dueño."""
    momento = ahora or datetime.now(UTC)
    usuario_id: str | None = None

    if token:
        registro = _por_hash(uow.requiere_sesion(), hash_refresh_token(token))
        if registro is not None:
            usuario_id = registro.usuario_id
            if registro.revocado_en is None:
                registro.revocado_en = momento
                uow.requiere_sesion().flush()

    if access_token and politica is not None:
        duenio_access = revocar_access(
            uow, token=access_token, politica=politica, ahora=momento
        )
        usuario_id = usuario_id or duenio_access

    return usuario_id


def limpiar_tokens(
    uow: UnitOfWork,
    *,
    ahora: datetime | None = None,
    retencion_dias: int = RETENCION_DIAS_POR_DEFECTO,
) -> LimpiezaTokens:
    """Poda tokens que ya no pueden usarse ni sirven para auditar el reuso.

    - Refresh expirados o revocados hace más de ``retencion_dias``.
    - Access revocados cuyo ``expira_en`` ya pasó (el JWT se rechaza solo).
    """
    momento = ahora or datetime.now(UTC)
    limite = momento - timedelta(days=retencion_dias)
    sesion = uow.requiere_sesion()

    refresh = sesion.execute(
        delete(RefreshToken).where(
            or_(
                RefreshToken.expira_en < limite,
                and_(
                    RefreshToken.revocado_en.is_not(None),
                    RefreshToken.revocado_en < limite,
                ),
            )
        )
    )
    access = sesion.execute(
        delete(AccessTokenRevocado).where(AccessTokenRevocado.expira_en < momento)
    )
    sesion.flush()

    return LimpiezaTokens(
        refresh_eliminados=int(getattr(refresh, "rowcount", 0) or 0),
        access_eliminados=int(getattr(access, "rowcount", 0) or 0),
    )
