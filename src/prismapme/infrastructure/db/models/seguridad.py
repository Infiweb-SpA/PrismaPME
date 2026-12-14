"""Usuarios y sesiones persistentes (ADR-004)."""

from __future__ import annotations

from datetime import UTC, datetime

from sqlalchemy import ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from prismapme.infrastructure.db.base import Base, ConIdentificador, ConMarcasDeTiempo


class Usuario(ConIdentificador, ConMarcasDeTiempo, Base):
    __tablename__ = "usuario"

    nombre: Mapped[str] = mapped_column(String(200))
    correo: Mapped[str] = mapped_column(String(254), unique=True)
    hash_clave: Mapped[str] = mapped_column(String(255))
    activo: Mapped[bool] = mapped_column(default=True)
    intentos_fallidos: Mapped[int] = mapped_column(default=0)
    bloqueado_hasta: Mapped[datetime | None] = mapped_column(default=None)
    # Todo access token emitido antes de este momento deja de servir en el acto.
    sesiones_revocadas_en: Mapped[datetime | None] = mapped_column(default=None)

    def __repr__(self) -> str:
        return f"Usuario(id={self.id!r}, correo={self.correo!r})"


class RefreshToken(ConIdentificador, ConMarcasDeTiempo, Base):
    """Sesión de refresco. El token en claro nunca se guarda."""

    __tablename__ = "refresh_token"

    usuario_id: Mapped[str] = mapped_column(
        ForeignKey("usuario.id", ondelete="CASCADE"), nullable=False, index=True
    )
    hash_token: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    expira_en: Mapped[datetime] = mapped_column(nullable=False)
    revocado_en: Mapped[datetime | None] = mapped_column(default=None)
    reemplazado_por_id: Mapped[str | None] = mapped_column(
        ForeignKey("refresh_token.id", ondelete="SET NULL"), default=None
    )

    def __repr__(self) -> str:
        return f"RefreshToken(id={self.id!r}, usuario_id={self.usuario_id!r})"


class Rol(ConIdentificador, Base):
    """Rol del sistema. Los cinco roles base son de sistema y no se editan."""

    __tablename__ = "rol"

    nombre: Mapped[str] = mapped_column(String(40), unique=True, nullable=False)
    descripcion: Mapped[str] = mapped_column(String(200), default="")
    es_sistema: Mapped[bool] = mapped_column(default=True)

    def __repr__(self) -> str:
        return f"Rol(nombre={self.nombre!r})"


class Permiso(ConIdentificador, Base):
    """Permiso granular con forma ``recurso.accion``."""

    __tablename__ = "permiso"

    codigo: Mapped[str] = mapped_column(String(80), unique=True, nullable=False)
    descripcion: Mapped[str] = mapped_column(String(200), default="")

    def __repr__(self) -> str:
        return f"Permiso(codigo={self.codigo!r})"


class RolPermiso(ConIdentificador, Base):
    __tablename__ = "rol_permiso"
    __table_args__ = (UniqueConstraint("rol_id", "permiso_id"),)

    rol_id: Mapped[str] = mapped_column(
        ForeignKey("rol.id", ondelete="CASCADE"), nullable=False, index=True
    )
    permiso_id: Mapped[str] = mapped_column(
        ForeignKey("permiso.id", ondelete="CASCADE"), nullable=False, index=True
    )


class UsuarioRolEstablecimiento(ConIdentificador, ConMarcasDeTiempo, Base):
    """Asignación de un rol a un usuario dentro de un establecimiento."""

    __tablename__ = "usuario_rol_establecimiento"
    __table_args__ = (UniqueConstraint("usuario_id", "rol_id", "establecimiento_id"),)

    usuario_id: Mapped[str] = mapped_column(
        ForeignKey("usuario.id", ondelete="CASCADE"), nullable=False, index=True
    )
    rol_id: Mapped[str] = mapped_column(
        ForeignKey("rol.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    establecimiento_id: Mapped[str] = mapped_column(
        ForeignKey("establecimiento.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )


class AccessTokenRevocado(ConIdentificador, Base):
    """Denylist de access tokens: un ``jti`` revocado deja de servir al instante.

    Las filas se pueden borrar en cuanto ``expira_en`` pasa: un token vencido se
    rechaza igual por su propia fecha.
    """

    __tablename__ = "access_token_revocado"

    jti: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    usuario_id: Mapped[str] = mapped_column(
        ForeignKey("usuario.id", ondelete="CASCADE"), nullable=False, index=True
    )
    expira_en: Mapped[datetime] = mapped_column(nullable=False, index=True)
    creado_en: Mapped[datetime] = mapped_column(
        default=lambda: datetime.now(UTC), index=True
    )
