"""Administración de usuarios (F1.5).

El alta y la desactivación son de sistema, no de un establecimiento: un usuario
puede pertenecer a varios colegios con roles distintos.
"""

from __future__ import annotations

from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from prismapme.application import auth
from prismapme.errores import NoEncontrado
from prismapme.infrastructure.db.models import RefreshToken, Usuario
from prismapme.infrastructure.db.unit_of_work import UnitOfWork


def listar(uow: UnitOfWork) -> list[Usuario]:
    sentencia = select(Usuario).order_by(Usuario.nombre)
    return list(uow.requiere_sesion().scalars(sentencia))


def _revocar_sesiones(
    sesion: Session, usuario_id: str, momento: datetime
) -> None:
    for registro in sesion.scalars(
        select(RefreshToken).where(
            RefreshToken.usuario_id == usuario_id,
            RefreshToken.revocado_en.is_(None),
        )
    ):
        registro.revocado_en = momento
    sesion.flush()


def cambiar_activo(
    uow: UnitOfWork, usuario_id: str, *, activo: bool, ahora: datetime | None = None
) -> Usuario:
    sesion = uow.requiere_sesion()
    usuario = sesion.get(Usuario, usuario_id)
    if usuario is None:
        raise NoEncontrado("El usuario no existe.")

    usuario.activo = activo
    if not activo:
        # Desactivar debe cerrar las sesiones ya abiertas, no solo impedir el login.
        momento = ahora or datetime.now(UTC)
        _revocar_sesiones(sesion, usuario_id, momento)
        usuario.sesiones_revocadas_en = momento
    sesion.flush()
    return usuario


def crear(
    uow: UnitOfWork, *, nombre: str, correo: str, clave: str
) -> Usuario:
    return auth.crear_usuario(uow, nombre=nombre, correo=correo, clave=clave)
