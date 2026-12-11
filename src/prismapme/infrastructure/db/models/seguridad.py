"""Usuarios y sesiones persistentes (ADR-004)."""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import ForeignKey, String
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
